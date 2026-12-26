// node times.cjs <n> <x0> <y0> <w> <h> <scale> <cols> <t...> -> out/_t<n>.png : the same patch of a screen at several moments
const {shot,big,K}=require("./build.cjs"),[n,x,y,w,h,S,C,...T]=process.argv.slice(2).map(Number);const c=K.canvas(w*S*C,h*S*Math.ceil(T.length/C),"000000");
T.forEach((t,i)=>{const m=big(shot(n,t+.001),S,x,y,w,h);for(let q=0;q<m.h;q++)m.px.copy(c.px,(((i/C|0)*m.h+q)*c.w+(i%C)*m.w)*3,q*m.w*3,(q+1)*m.w*3)});K.png(__dirname+"/out/_t"+n+".png",c);
