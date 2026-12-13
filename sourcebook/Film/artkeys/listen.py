import io, base64, sys, wave
from infer import live,sp
raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-filter_threads','1','-i',str(live),'-ss',sys.argv[1],'-t',sys.argv[2],'-map','0:a:0','-ar','16000','-ac','1','-f','s16le','-'])
buf=io.BytesIO()
with wave.open(buf,'wb') as wav:
    wav.setnchannels(1);wav.setframerate(16000);wav.setsampwidth(2);wav.writeframes(raw)
print(base64.b64encode(buf.getvalue()).decode('ascii'))
