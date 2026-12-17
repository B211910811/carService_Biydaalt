import io
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

from django.conf import settings

from .models import Product

ARTIFACT_DIR = Path(settings.BASE_DIR) / 'ml' / 'carParts_artifacts'
MIN_PERCENT = 10
TOP_CLASSES = 5 
MIN_SIMILARITY = 0.5

TEMPERATURE = 0.05

_state = {}


def _load():
    """Загваруудыг нэг удаа ачаална (эхний хайлтад л удаан)."""
    if _state:
        return _state

    import faiss
    import open_clip
    import torch
    import torch.nn.functional as F
    from torch import nn

    meta = json.loads((ARTIFACT_DIR / 'meta.json').read_text(encoding='utf-8'))

    class Head(nn.Module):
        def __init__(self, in_dim, out_dim):
            super().__init__()
            # head.pt-ийн түлхүүр: net.0.*, net.2.*
            self.net = nn.Sequential(
                nn.Linear(in_dim, 512),
                nn.ReLU(),                      # СУРГАЛТЫН кодтойгоо тулгаж шалга
                nn.Linear(512, out_dim),
            )

        def forward(self, x):
            return F.normalize(self.net(x), dim=-1)

    clip_model, _, preprocess = open_clip.create_model_and_transforms(
        meta['model_name'], pretrained=meta['pretrained']
    )
    clip_model.eval()

    head = Head(meta['feature_dim'], meta['embedding_dim'])
    head.load_state_dict(
        torch.load(ARTIFACT_DIR / 'head.pt', map_location='cpu', weights_only=True)
    )
    head.eval()

    index = faiss.read_index(str(ARTIFACT_DIR / 'products.index'))
    catalog = json.loads((ARTIFACT_DIR / 'catalog.json').read_text(encoding='utf-8'))

    _state.update(
        torch=torch, F=F, clip=clip_model, preprocess=preprocess,
        head=head, index=index, catalog=catalog, classes=meta['classes'],
    )
    return _state


# def search(image_bytes):
#     """Зургийн bytes → ([{label, percent}, ...], хамгийн ойр хөршийн cosine)."""
#     from PIL import Image

#     st = _load()
#     torch, F = st['torch'], st['F']

#     img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
#     x = st['preprocess'](img).unsqueeze(0)

#     with torch.no_grad():
#         feats = st['clip'].encode_image(x)
#         feats = F.normalize(feats, dim=-1)      # сургалттай ижил байх ёстой
#         emb = st['head'](feats)

#     query = emb.numpy().astype('float32')
#     index = st['index']
#     scores, ids = index.search(query, index.ntotal)    # бүх галерей, буурах дарааллаар

#     # төрөл бүрийн хамгийн ойр (хамгийн өндөр) cosine
#     n_classes = len(st['classes'])
#     best = {}
#     for score, idx in zip(scores[0], ids[0]):
#         name = st['catalog'][idx]['product_id']
#         if name not in best:
#             best[name] = float(score)
#             if len(best) == n_classes:
#                 break

#     names = list(best)
#     sims = np.array([best[n] for n in names])
#     z = sims / TEMPERATURE
#     z -= z.max()
#     probs = np.exp(z)
#     probs /= probs.sum()

#     order = np.argsort(-probs)[:TOP_CLASSES]
#     predictions = [
#         {'name': names[i], 'label': names[i].title(), 'percent': round(float(probs[i]) * 100, 1)}
#         for i in order
#     ]
#     return predictions, float(sims.max())
def _open(source):
    """Зургийг нээж, утасны зургийн эргэлтийг засна."""
    from PIL import Image, ImageOps
    return ImageOps.exif_transpose(Image.open(source)).convert('RGB')


def _embed(img):
    """Зураг → (OpenCLIP 512 вектор, head-ийн 256 вектор)."""
    st = _load()
    torch, F = st['torch'], st['F']
    x = st['preprocess'](img).unsqueeze(0)
    with torch.no_grad():
        feats = F.normalize(st['clip'].encode_image(x), dim=-1)
        emb = st['head'](feats)
    return feats.numpy().astype('float32'), emb.numpy().astype('float32')


def _predict(emb):
    """head-ийн вектор → (төрлийн таамаглал, хамгийн ойр cosine)."""
    st = _load()
    index = st['index']
    scores, ids = index.search(emb, index.ntotal)

    n_classes = len(st['classes'])
    best = {}
    for score, idx in zip(scores[0], ids[0]):
        name = st['catalog'][idx]['product_id']
        if name not in best:
            best[name] = float(score)
            if len(best) == n_classes:
                break

    names = list(best)
    sims = np.array([best[n] for n in names])
    z = sims / TEMPERATURE
    z -= z.max()
    probs = np.exp(z)
    probs /= probs.sum()

    order = np.argsort(-probs)[:TOP_CLASSES]
    predictions = [
        {'name': names[i], 'label': names[i].title(), 'percent': round(float(probs[i]) * 100, 1)}
        for i in order
    ]
    return predictions, float(sims.max())


def search(image_bytes):
    """Хэрэглэгчийн зураг → (таамаглал, хамгийн ойр cosine, OpenCLIP вектор)."""
    feats, emb = _embed(_open(io.BytesIO(image_bytes)))
    predictions, top_score = _predict(emb)
    return predictions, top_score, feats[0]


def index_product(product):
    """Барааны зургийг вектор болгож хадгална."""
    if not product.image:
        return False
    with product.image.open('rb') as f:
        feats, emb = _embed(_open(f))
    if not product.part_type:
        product.part_type = _predict(emb)[0][0]['name']
    product.clip_vector = feats[0].tobytes()
    product.vector_image = product.image.name
    product.save(update_fields=['part_type', 'clip_vector', 'vector_image'])
    return True


def similar_products(predictions, query_vector):
    """Таамагласан төрлийн барааг зургийн төстэй байдлаар эрэмбэлнэ."""
    types = [p['name'] for i, p in enumerate(predictions) if i == 0 or p['percent'] >= MIN_PERCENT]
    products = list(Product.objects.filter(part_type__in=types).select_related('category'))

    for product in products:
        fresh = product.clip_vector and product.image and product.vector_image == product.image.name
        product.similarity = (
            float(np.frombuffer(product.clip_vector, dtype='float32') @ query_vector) if fresh else -1.0
        )
    products.sort(key=lambda p: (types.index(p.part_type), -p.similarity))
    return products

def products_for(predictions):
    """Таамагласан төрлүүдийн нэртэй барааг эрэмбээр нь олно."""
    found, seen = [], set()
    for p in predictions:
        qs = Product.objects.filter(name__icontains=p['name']).select_related('category')
        for product in qs:
            if product.id not in seen:
                seen.add(product.id)
                found.append(product)
    return found