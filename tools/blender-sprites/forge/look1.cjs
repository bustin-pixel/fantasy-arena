const {decode,canvas,png,blit}=require("../chests/sheet.cjs");const S=6,c=canvas(130*S+12+400,110*S,"3a3a40");blit(c,decode("out/_q1.png"),60,60,130,110,0,0,S);
[0,1,2,3,4].forEach(i=>{const m=decode("out/light1_"+i+".png");blit(c,m,12,52,45,32,130*S+12,i*132,4);blit(c,m,98,26,52,32,130*S+12+190,i*132,4)});png("out/_z.png",c)
