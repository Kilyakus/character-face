import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const root=new URL('../',import.meta.url);
test('Studio reads the external project FBX and PNG resources',()=>{
 const name='Face';const html=readFileSync(new URL(name+'-Studio.html',root),'utf8');
 assert.doesNotMatch(html,/S2F5ZGFyYSBGQlggQmluYXJ5|iVBORw0KGgo|fbxData|first=unpack\('/);
 assert.ok(Buffer.byteLength(html)<1024*1024);
 const manifest=JSON.parse(html.split('id="studio-files">')[1].split('</script>')[0]);
 assert.equal(manifest.model,`reference/models/head/FBX/${name}.fbx`);
 for(const path of [manifest.model,...['assets','maps','lite'].flatMap(k=>Object.values(manifest[k]))])assert.ok(existsSync(new URL(path,root)),path);
});
