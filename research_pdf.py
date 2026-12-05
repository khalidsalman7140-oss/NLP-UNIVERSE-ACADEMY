"""Extract plain text from a bounded source PDF; no PDF code is executed."""
import sys,json
try:
    import resource
except ImportError:
    resource=None
if resource:
    resource.setrlimit(resource.RLIMIT_CPU,(12,13))
    resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2))
from io import BytesIO
from pypdf import PdfReader

if __name__=='__main__':
    data=sys.stdin.buffer.read(12_000_001)
    if not data.startswith(b'%PDF-') or len(data)>12_000_000: sys.exit(2)
    reader=PdfReader(BytesIO(data),strict=False)
    if reader.is_encrypted: sys.exit(2)
    n=len(reader.pages)
    if n>180: sys.exit(2)
    pages=[{'page':i+1,'text':(reader.pages[i].extract_text() or '')[:11000]} for i in range(min(n,20))]
    print(json.dumps({'pages':pages,'total_pages':n,'title':str((reader.metadata or {}).get('/Title') or '')[:400]},ensure_ascii=True))
