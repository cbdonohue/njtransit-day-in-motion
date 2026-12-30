const t=require('topojson-client'),fs=require('fs');
const st=require('us-atlas/states-10m.json'),co=require('us-atlas/counties-10m.json');
const B=[-77.2,38.2,-72.2,42.2];
const enc=l=>{let q=l.map(p=>[Math.round(p[0]*1e4),Math.round(p[1]*1e4)]),o=[...q[0]];for(let i=1;i<q.length;i++){const a=q[i][0]-q[i-1][0],b=q[i][1]-q[i-1][1];if(a||b)o.push(a,b)}return o};
const hit=l=>l.some(p=>p[0]>B[0]&&p[0]<B[2]&&p[1]>B[1]&&p[1]<B[3]);
const out=[];
for(const g of st.objects.states.geometries){if(!['34','36','42','10','24','09'].includes(g.id))continue;
 const f=t.feature(st,g).geometry;for(const poly of f.type=='Polygon'?[f.coordinates]:f.coordinates)if(hit(poly[0]))out.push([g.id=='34'?'nj':'land',enc(poly[0])])}
const nj={type:'GeometryCollection',geometries:co.objects.counties.geometries.filter(g=>g.id.startsWith('34'))};
for(const l of t.mesh(co,nj,(a,b)=>a!==b).coordinates)out.push(['county',enc(l)]);
fs.writeFileSync('../docs/data/basemap.json','[\n'+out.map(r=>JSON.stringify(r)).join(',\n')+'\n]\n');console.log(out.length,fs.statSync('../docs/data/basemap.json').size)
