import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import verify_native_apk as v
v.REQUIRED={'libsherpa-onnx-jni.so'}
sys.exit(v.main())
