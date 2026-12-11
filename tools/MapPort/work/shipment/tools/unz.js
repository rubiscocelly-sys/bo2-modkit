const fs=require('fs'),z=require('zlib');
const b=fs.readFileSync(process.argv[2]);
const off=b.indexOf(Buffer.from([0x28,0xb5,0x2f,0xfd]));
console.log('frame at',off,'hdr',b.subarray(0,off).toString('hex'));
const out=z.zstdDecompressSync(b.subarray(off));
fs.writeFileSync(process.argv[3],out);console.log('out',out.length);
