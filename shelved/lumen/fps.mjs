// Real (not virtual-time) frame rate through the DevTools protocol. usage: node fps.mjs
import {spawn} from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const src=fs.readFileSync('dist/_fps.html','utf8');
const run=async([text,size],k)=>{const f=path.resolve(`dist/_fps${k}.html`);fs.writeFileSync(f,src.replace('TEXT',text).replace('SIZE',size));
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'fps')),port=9340+k;
 const p=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new',`--remote-debugging-port=${port}`,`--user-data-dir=${dir}`,'--allow-file-access-from-files','--window-size=1400,500','file:///'+f.replaceAll('\\','/')],{stdio:'ignore'});
 let title='';for(let i=0;i<60&&!title.startsWith('fps');i++){await new Promise(r=>setTimeout(r,500));try{title=(await(await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t=>t.type=='page').title}catch{}}
 p.kill();return `${text} @${size}px: ${title}`};
let k=0;for(const j of [['LUMEN',240],['LUMEN',120],['LIGHT MOVES',150]])console.log(await run(j,k++)); // one at a time: parallel runs would compete for the GPU
