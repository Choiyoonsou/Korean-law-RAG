"""임베딩 검색. 색인 없이 모든 조문과 비교해서 근사 오차가 없다."""
import torch


def batches(lengths, tokens_per_batch, max_items=512):
    """길이가 비슷한 글끼리 묶는다. 가장 긴 글 x 개수가 한도를 넘지 않는다."""
    batch, longest = [], 0
    for row in sorted(range(len(lengths)), key=lambda i: -lengths[i]):
        longest = max(longest, lengths[row])
        if batch and (longest * (len(batch) + 1) > tokens_per_batch or len(batch) >= max_items):
            yield batch
            batch, longest = [], lengths[row]
        batch.append(row)
    if batch:
        yield batch


def token_lengths(tokenizer, texts, limit):
    lengths = []
    for start in range(0, len(texts), 10000):
        ids = tokenizer(texts[start:start + 10000], truncation=True, max_length=limit)["input_ids"]
        lengths += [len(row) for row in ids]
    return lengths


def top(scores, best, rows, k):
    """지금까지의 상위 k개와 새 점수를 합친다. best는 (점수, 순번) 또는 None"""
    rows = torch.as_tensor(rows, device=scores.device).expand(scores.shape[0], -1)
    if best is not None:
        scores, rows = torch.cat([best[0], scores], 1), torch.cat([best[1], rows], 1)
    values, at = scores.topk(min(k, scores.shape[1]), dim=1)
    return values, rows.gather(1, at)


def max_sim(queries, documents, mask):
    """질문 토큰마다 가장 비슷한 문서 토큰의 점수를 더한다. (질문, 토큰, 차원) x (문서, 토큰, 차원)"""
    similarity = torch.einsum("qtd,nsd->qnts", queries, documents)
    return similarity.masked_fill(~mask[None, :, None, :], float("-inf")).amax(-1).sum(-1)


def exact(vectors):
    """16비트 계산에서 생긴 길이 오차를 없앤다."""
    return torch.nn.functional.normalize(vectors.float(), dim=-1)


def load(config, max_tokens, device):
    from sentence_transformers import MultiVectorEncoder, SentenceTransformer

    kind = MultiVectorEncoder if config["kind"] == "multi" else SentenceTransformer
    model = kind(config["repo"], revision=config["revision"], device=device, model_kwargs={"dtype": torch.bfloat16})
    model.max_seq_length = max_tokens
    if config["kind"] == "multi":  # 다중 벡터 모델은 문서 길이를 따로 갖고 있어 위 설정을 무시한다
        model[0].document_length = max_tokens
    return model


@torch.inference_mode()
def search(model, config, texts, questions, max_tokens, k=100, progress=None):
    """질문마다 [(글 순번, 점수)] k개"""
    multi, best, done = config["kind"] == "multi", None, 0
    if multi:
        queries = torch.stack([exact(q) for q in model.encode_query(questions)])
    else:
        queries = exact(model.encode(questions, prompt_name="query" if model.prompts.get("query") else None,
                               convert_to_tensor=True, normalize_embeddings=True))
    lengths = token_lengths(model.tokenizer, texts, max_tokens)
    for rows in batches(lengths, config["tokens_per_batch"]):
        part = [texts[row] for row in rows]
        if multi:
            vectors = [exact(v) for v in model.encode_document(part, batch_size=len(part),
                                                                 show_progress_bar=False)]
            padded = torch.nn.utils.rnn.pad_sequence(vectors, batch_first=True)
            sizes = torch.tensor([len(v) for v in vectors], device=padded.device)
            mask = torch.arange(padded.shape[1], device=padded.device)[None] < sizes[:, None]
            scores = torch.cat([max_sim(queries, padded[i:i + 64], mask[i:i + 64]) for i in range(0, len(part), 64)], 1)
        else:
            vectors = exact(model.encode(part, batch_size=len(part), convert_to_tensor=True, normalize_embeddings=True,
                                   show_progress_bar=False))
            scores = queries @ vectors.T
        best = top(scores, best, rows, k)
        done += len(rows)
        if progress:
            progress(done)
    return [[(int(r), float(s)) for r, s in zip(rs, ss)] for ss, rs in zip(best[0].tolist(), best[1].tolist())]
