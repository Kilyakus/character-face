import {createServer} from 'node:http';
import {readFileSync,createReadStream,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
const root=fileURLToPath(new URL('.',import.meta.url));
const kind='Face', page=kind+'-Studio.html';
const inventory=JSON.parse(readFileSync(join(root,page),'utf8').split('id="studio-files">')[1].split('</script>')[0]);
const allow=new Set([page,inventory.model,...['assets','maps','lite'].flatMap(key=>Object.values(inventory[key]))]);
const server=createServer((req,res)=>{
 try{
  const path=decodeURIComponent(new URL(req.url,'http://localhost').pathname.slice(1))||page;
  if(!allow.has(path)||!['HEAD','GET'].includes(req.method))throw Error();
  const file=join(root,path),size=statSync(file).size;
  res.writeHead(200,{'Content-Type':path===page?'text/html; charset=utf-8':path.endsWith('.png')?'image/png':'application/octet-stream','Content-Length':size,'Cache-Control':'no-cache'});
  if(req.method==='HEAD')return res.end();
  createReadStream(file).on('error',()=>res.destroy()).pipe(res);
 }catch{res.writeHead(404);res.end('Not found')}
});
server.listen(Number(process.env.PORT||8080),'127.0.0.1',()=>console.log(`${kind} Studio: http://127.0.0.1:${server.address().port}/`));
