from pathlib import Path
import io,wave,json,sys,base64
path=Path('inputs/studio/ear/full.wav')
b=io.BytesIO()
with wave.open(str(path)) as w, wave.open(b,'wb') as out:
    out.setparams(w.getparams()); sr=w.getframerate()
    for start,end in json.loads(sys.argv[1]):
        w.setpos(round(sr*start)); out.writeframes(w.readframes(round(sr*(end-start)))); out.writeframes(b'\x00\x00'*round(.20*sr))
print(base64.b64encode(b.getvalue()).decode())
