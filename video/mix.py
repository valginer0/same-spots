import json,subprocess
I=json.load(open('timing.json'));st=I['st'];n=14;V=''
ts=lambda s:('%02d:%02d:%06.3f'%(s//3600,s%3600//60,s%60)).replace('.',',')
open('captions.srt','w').write(''.join(f"{i+1}\n{ts(a)} --> {ts(b)}\n{t}\n\n" for i,(a,b,t) in enumerate(I['C'])))
open('parts.txt','w').write(''.join(f"file part{k}.mp4\n" for k in range(4)))
inp=[];f=[]
for i in range(n): inp+=['-i',f'{V}l{i}.wav'];f.append(f'[{i+1}:a]adelay={int(st[i]*1000)}:all=1[a{i}]')
fc=';'.join(f)+';'+''.join(f'[a{i}]' for i in range(n))+f'amix=inputs={n}:normalize=0,loudnorm=I=-16:TP=-1.5,aresample=48000,apad[a]'
subprocess.check_call(['ffmpeg','-v','error','-y','-f','concat','-i','parts.txt',*inp,'-filter_complex',fc,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart','same-spots.mp4'])
