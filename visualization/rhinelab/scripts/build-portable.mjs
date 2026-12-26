// 只在维护者打包时运行。模型和脚本全部内嵌，不读取任何用户档案。
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { build } from "vite";
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { draco, prune, weld } from "@gltf-transform/functions";
import draco3d from "draco3dgltf";

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  "draco3d.encoder": await draco3d.createEncoderModule({}),
});
const chunks = new Map();
const files = {};
function id(bytes) {
  const data = bytes.toString("base64");
  if (!chunks.has(data)) chunks.set(data, chunks.size);
  return chunks.get(data);
}
// 按 GLB 的 bufferView 拆分，两种展示状态共用同一几何体时只保留一份。
for (const file of ["archive-cassette.glb", "archive-assembly.glb"]) {
  const doc = await io.read("public/assets/" + file);
  const root = doc.getRoot();
  if (root.listTextures().length) throw Error("模型已使用贴图，需重新检查 UV");
  for (const mesh of root.listMeshes()) {
    for (const p of mesh.listPrimitives()) {
      for (const key of p.listSemantics()) if (key.startsWith("TEXCOORD")) p.setAttribute(key, null);
    }
  }
  await doc.transform(
    prune({keepExtras: true, keepLeaves: true, keepAttributes: true}),
    weld(),
    draco({method:"edgebreaker", encodeSpeed:0, decodeSpeed:5, quantizePosition:15, quantizeNormal:10}),
  );
  const glb = Buffer.from(await io.writeBinary(doc));
  const end = 20 + glb.readUInt32LE(12);
  const {bufferViews} = JSON.parse(glb.subarray(20, end).toString());
  const offsets = [0, ...bufferViews.map(v => end + 8 + (v.byteOffset || 0)), glb.length];
  files[file] = offsets.slice(1).map((stop,i) => id(glb.subarray(offsets[i],stop)));
  console.log(file, root.listMeshes().length, "个网格");
}
for (const file of ["draco_decoder.wasm", "draco_wasm_wrapper.js"]) {
  files[file] = [id(readFileSync("node_modules/three/examples/jsm/libs/draco/gltf/" + file))];
}

const built = await build({
  configFile:false, publicDir:false, mode:"portable", envFile:false,
  define:{__RHINE_MODELS__:"{}", __RHINE_NOVECENTO__:"false"},
  plugins:[{
    name:"local-archives", enforce:"pre",
    resolveId(name) {
      if (name === "../content/archives.json") return "\0local-archives";
    },
    load(name) {
      if (name === "\0local-archives") return 'export default JSON.parse(document.getElementById("cw-data").textContent)';
    },
  }],
  build:{write:false, cssCodeSplit:false, rollupOptions:{input:"src/main.ts",output:{inlineDynamicImports:true}}},
});
const js = built.output.find(f => f.type === "chunk").code;
const css = built.output.find(f => f.fileName.endsWith(".css")).source;
const data = JSON.stringify({files, chunks:[...chunks.keys()]});
if (!js.includes("cw-data") || /<\/script/i.test(js)) throw Error("离线页面构建检查失败");
const html = `<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>高校辅导员 · 本地工作档案</title><style>${css}</style>
<body><main id="viewport"><div id="stage"></div></main>
<script id="cw-data" type="application/json">__CW_LOCAL_DATA__</script>
<script id="cw-models" type="application/json">${data}</script>
<script type="module">${js}</script></body></html>`;
const payload = gzipSync(html,{level:9});
mkdirSync("dist/portable",{recursive:true});
writeFileSync("dist/portable/viewer.html.gz",payload);
console.log("离线查看器",payload.length,"字节");
