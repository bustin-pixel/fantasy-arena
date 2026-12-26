// marks that vanish or appear for a single frame of a loop, per colour group
const {decode}=require('../sheets/briefs/png.cjs');const id=process.argv[2];const dir=process.argv[3]||require('path').join(__dirname,'../../../public/sprites/pixel/blender');
const isRed=(r,g,b)=>r>70&&r>g*1.9&&r>b*1.9&&g<60, isEye=(r,g,b)=>r>200&&g>110&&b<110, isPale=(r,g,b)=>r>215&&g>190&&b>140;
for(const an of ['walk','idle'])for(const d of ['s','se','e','ne','n','nw','w','sw']){const a=decode(`${dir}/${id}_${d}_${an}.png`),c=a.h;const o={red:[],eye:[],pale:[]};for(let f=0;f<8;f++){let R=0,E=0,P=0;for(let y=0;y<c;y++)for(let x=0;x<c;x++){const p=(y*a.w+f*c+x)*4;if(!a.data[p+3])continue;const [r,g,b]=a.data.subarray(p,p+3);if(isRed(r,g,b))R++;if(isEye(r,g,b))E++;if(isPale(r,g,b))P++}o.red.push(R);o.eye.push(E);o.pale.push(P)}
for(const k in o){const v=o[k];for(let f=0;f<8;f++){const l=v[(f+7)%8],r=v[(f+1)%8];if((v[f]===0&&l>1&&r>1)||(v[f]>1&&l===0&&r===0))console.log(id,an,d,k,'frame',f,v.join(' '))}}}
