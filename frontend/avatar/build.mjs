import {build} from 'esbuild';
import {cp, mkdir, rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';

const source=fileURLToPath(new URL('./',import.meta.url));
const destination=fileURLToPath(new URL('../public/avatar/',import.meta.url));
// This output is owned solely by this script. Source assets remain in avatar/public.
await rm(destination,{recursive:true,force:true});
await mkdir(destination,{recursive:true});
await cp(`${source}public`,destination,{recursive:true});
await build({entryPoints:[`${source}src/main.js`],bundle:true,format:'esm',minify:true,target:['es2020'],outfile:`${destination}app.js`});
console.log('Avatar studio built into frontend/public/avatar/');
