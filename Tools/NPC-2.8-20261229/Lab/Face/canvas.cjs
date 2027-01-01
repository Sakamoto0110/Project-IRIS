// Offline Canvas harness. Use a project package or the one installed with Node.
const path = require("node:path");
const fs = require("node:fs");
const libraryPath = [__dirname, path.resolve(path.dirname(process.execPath), "..")];
const canvas = require(require.resolve("@napi-rs/canvas", {paths: libraryPath}));
const root = path.resolve(__dirname, "../..");
const target = path.join(root, "artifacts/face");
const read = file => canvas.loadImage(path.join(root,file));
const save = (surface,name) => fs.writeFileSync(path.join(target,name), surface.toBuffer("image/png"));
const layer = (w,h) => canvas.createCanvas(w,h).getContext("2d");
module.exports = {read,save,layer,root,target,canvas,fs,path};
