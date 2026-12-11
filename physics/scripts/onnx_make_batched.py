#!/usr/bin/env python3
"""Makes the batch dimension of a distilled GPC MLP (tools/export_onnx_gpc.py --student_file) dynamic, so that
one ONNX Runtime call evaluates N characters. The graph itself is batch-agnostic; only the declared shapes
change. The mimickit_config metadata is kept. Checks batched against one-at-a-time outputs.

    python scripts/onnx_make_batched.py MimicKit/web/gpc_robust3_mlp.onnx web/models/gpc_robust3_mlp_batched.onnx
"""
import sys
import numpy as np
import onnx
import onnxruntime as ort

src, dst = sys.argv[1], sys.argv[2]
m = onnx.load(src)
for t in list(m.graph.input) + list(m.graph.output):
    t.type.tensor_type.shape.dim[0].ClearField("dim_value")
    t.type.tensor_type.shape.dim[0].dim_param = "N"
del m.graph.value_info[:]
onnx.checker.check_model(m)
onnx.save(m, dst)
a = ort.InferenceSession(src, providers=["CPUExecutionProvider"])
b = ort.InferenceSession(dst, providers=["CPUExecutionProvider"])
d = a.get_inputs()[0].shape[1]
x = np.random.randn(32, d).astype(np.float32)
ref = np.concatenate([a.run(None, {"obs": x[i:i + 1]})[0] for i in range(32)])
out = b.run(None, {"obs": x})[0]
print("batched vs single max diff {:.2e}, obs dim {}, wrote {}".format(float(np.abs(ref - out).max()), d, dst))
assert np.abs(ref - out).max() < 1e-4
