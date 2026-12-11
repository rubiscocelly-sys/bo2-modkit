const fs=require('fs'),z=require('zlib');
const zone=fs.readFileSync(process.argv[2]);
const h=Buffer.alloc(21); h.write('IWffu100',0,'latin1'); h.writeUInt32LE(1,8); h[12]=0;
fs.writeFileSync(process.argv[3],Buffer.concat([h,z.deflateSync(zone,{level:6})]));
