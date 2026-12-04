import {build} from 'esbuild';
import {mkdir,cp,rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const here=path.dirname(fileURLToPath(import.meta.url));
const frontend=path.resolve(here,'../..');
const output=path.resolve(process.env.PROGRESS_BUILD_DIR||path.join(frontend,'avatar/dist-progress'));
await mkdir(output,{recursive:true});
await build({entryPoints:[path.join(frontend,'avatar/src/progress-viewer.js')],bundle:true,format:'esm',target:'es2022',minify:true,outfile:path.join(output,'progress.js'),legalComments:'none'});
for(const [name,source]of[['draco','three/examples/jsm/libs/draco/gltf'],['basis','three/examples/jsm/libs/basis']]){
 const target=path.join(output,name);await rm(target,{recursive:true,force:true});await cp(path.join(frontend,'node_modules',source),target,{recursive:true});
}
console.log(`Progress viewer built: ${output}`);
