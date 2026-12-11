import io
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

from django.conf import settings
from django.db.models import Q

from .models import Product

ARTIFACT_DIR = Path(settings.BASE_DIR) / 'ml' / 'carParts_artifacts'
TOP_K = 30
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


def search(image_bytes):
    """Зургийн bytes → ([{label, percent}, ...], хамгийн ойр хөршийн cosine)."""
    from PIL import Image

    st = _load()
    torch, F = st['torch'], st['F']

    img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    x = st['preprocess'](img).unsqueeze(0)

    with torch.no_grad():
        feats = st['clip'].encode_image(x)
        feats = F.normalize(feats, dim=-1)      # сургалттай ижил байх ёстой
        emb = st['head'](feats)

    query = emb.numpy().astype('float32')
    index = st['index']
    scores, ids = index.search(query, index.ntotal)    # бүх галерей, буурах дарааллаар

    # төрөл бүрийн хамгийн ойр (хамгийн өндөр) cosine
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