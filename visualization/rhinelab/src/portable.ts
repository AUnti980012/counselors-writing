import { LoadingManager } from "three";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// 上传包运行时只读当前 HTML 内嵌的资源。外部开发版继续走 Vite。
type PackedAssets = { chunks: string[]; files: Record<string, number[]> };
function unpack() {
  const el = document.getElementById("cw-models")!;
  const assets: PackedAssets = JSON.parse(el.textContent!);
  const chunks = assets.chunks.map(data => Uint8Array.from(atob(data), ch => ch.charCodeAt(0)));
  el.remove();
  const urls = new Map<string, string>();
  for (const [name, indexes] of Object.entries(assets.files)) {
    urls.set(name, URL.createObjectURL(new Blob(indexes.map(i => chunks[i]))));
  }
  return urls;
}

let decoder: DRACOLoader | undefined;
let manager: LoadingManager | undefined;
export function archiveLoader() {
  if (import.meta.env.MODE !== "portable") return new GLTFLoader();
  if (!manager) {
    const urls = unpack();
    manager = new LoadingManager().setURLModifier(url => {
      const asset = urls.get(url.split("/").pop()!);
      if (!asset) throw new Error("本地档案资源缺失 " + url);
      return asset;
    });
    decoder = new DRACOLoader(manager).setWorkerLimit(2);
  }
  return new GLTFLoader(manager).setDRACOLoader(decoder!);
}
