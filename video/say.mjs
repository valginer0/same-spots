import {KokoroTTS} from 'kokoro-js'; import fs from 'fs'; import {env} from '@huggingface/transformers'; env.localModelPath='m/'; env.allowRemoteModels=false;
const t=await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX',{dtype:'q8',device:'cpu'});
const L=JSON.parse(fs.readFileSync('lines.json')); const v=process.argv[2]||'af_heart';
const only=(process.env.ONLY||"").split(",").filter(Boolean).map(Number);for(let i=0;i<L.length;i++){if(only.length&&!only.includes(i))continue;const a=await t.generate(L[i].replace(/Pepys/g,"Peeps"),{voice:v});await a.save(`l${i}.wav`);console.log(i,(a.audio.length/a.sampling_rate).toFixed(2))}
