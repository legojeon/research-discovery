"""Local MiniLM CPU inference. Only load pinned, verified assets."""
import hashlib
from pathlib import Path
import os

ASSETS = {
    'dense': ('sentence-transformers/all-MiniLM-L6-v2','1110a243fdf4706b3f48f1d95db1a4f5529b4d41',
              'b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21',
              'be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037'),
}


def model_dir():
    return Path(os.environ.get('RD_MODELS', Path.home()/'.local/share/research-discovery/models'))


class Encoder:
    def __init__(self, folder=None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder = Path(folder or model_dir())
        kind = "dense"
        paths = [folder/(kind+suffix) for suffix in ('.onnx','.json')]
        for path, expected in zip(paths, ASSETS[kind][2:]):
            if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
                raise ValueError(f"Unexpected asset digest for {path.name}")
        self.tok = Tokenizer.from_file(str(paths[1]))
        self.tok.enable_truncation(max_length=128)
        self.tok.enable_padding()
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = 4
        opt.inter_op_num_threads = 1
        opt.log_severity_level = 3
        self.session = ort.InferenceSession(str(paths[0]),opt,providers=['CPUExecutionProvider'])

    def encode(self, items, batch=48):
        import numpy as np
        blocks = []
        for start in range(0,len(items),batch):
            records = self.tok.encode_batch(items[start:start+batch])
            fields = {key:np.asarray([getattr(record,attr) for record in records],dtype=np.int64)
                      for key,attr in (('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids'))}
            output = self.session.run(None,fields)[0]
            mask = fields['attention_mask'][:,:,None].astype('float32')
            pooled = (output * mask).sum(axis=1)
            blocks.append(pooled / np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-8))
        return np.concatenate(blocks)
