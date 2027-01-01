global using System;
global using System.Collections.Generic;
global using System.Linq;
global using System.Threading;
global using System.Threading.Tasks;
global using System.IO;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using CatgirlsStudio.App.Studio;
using CatgirlsStudio.Core;

if (args.Length != 3 || args[0] is not ("female" or "male"))
    throw new ArgumentException("Expected female|male STAGE ROOT");
bool male = args[0] == "male";
string batch = male ? "iris-male-isolation-01" : "iris-isolation-01";
var stage = Path.GetFullPath(args[1]);
var root = Path.GetFullPath(args[2]);
var tmp = Directory.CreateDirectory(Path.Combine(stage, "enhance")).FullName;
using var exclusive = new FileStream(Path.Combine(tmp,"worker.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None);
bool Stop() => File.Exists(Path.Combine(stage, "stop-upscale.txt"));
bool Done() => File.Exists(Path.Combine(stage, "api-done.txt"));
var stream = Path.Combine(tmp,"progress.jsonl");
var tempOutput = Directory.CreateDirectory(Path.Combine(tmp,"pending")).FullName;
var results = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
var failed = new Dictionary<string,(int count, DateTime retryAt)>(StringComparer.OrdinalIgnoreCase);
var options = new JsonSerializerOptions { WriteIndented=true, Encoder=JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
var logOpts = new JsonSerializerOptions { Encoder=JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
void Log(string state, string? id=null, object? details=null){
    var line = JsonSerializer.Serialize(new {time=DateTimeOffset.Now,pid=Environment.ProcessId,state,id,verified=results.Count,failed=failed.Count,details},logOpts);
    File.AppendAllText(stream,line+Environment.NewLine);
    Console.WriteLine(line);
}
void Require(bool condition, string message){
    if (!condition) throw new InvalidDataException(message);
}
string Sha(byte[] bytes)=>Convert.ToHexStringLower(SHA256.HashData(bytes));
bool SameDigest(string? s,string d)=>string.Equals(s,d,StringComparison.OrdinalIgnoreCase);
JsonObject ReadJson(string path) => JsonNode.Parse(File.ReadAllText(path))!.AsObject();
string? Value(JsonObject n,string key)=>n[key]?.GetValue<string>();
bool NoLink(string path) => (File.GetAttributes(path) & FileAttributes.ReparsePoint)==0;
void Publish(string path, byte[] bytes){
    var temporary = Path.Combine(tempOutput, Guid.NewGuid().ToString("N")+".tmp");
    try {
        using(var file = new FileStream(temporary,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            file.Write(bytes);
            file.Flush(true);
        }
        Require(Sha(File.ReadAllBytes(temporary))==Sha(bytes),"Staging digest mismatch");
        File.Move(temporary,path,false);
    } finally {
        if(File.Exists(temporary)) File.Delete(temporary);
    }
}
(int low,int high,int corners,int edges) Inspect(byte[] bytes,int width,int height){
    Require(bytes.Length>8 && bytes.AsSpan(0,8).SequenceEqual(new byte[]{137,80,78,71,13,10,26,10}),"PNG signature missing");
    Require(Png.SizeOf(bytes)==(width,height),"Unexpected PNG dimensions");
    var pixel=Png.Decode(bytes);
    var alphaMin=ImageOps.MinAlpha(pixel.Bgra);
    var alphaMax=ImageOps.MaxAlpha(pixel.Bgra);
    Require(alphaMin<=5 && alphaMax>=220,"Missing/invalid transparency or blank image");
    int corners=0, edges=0;
    for(int y=0;y<height;y++){
        for(int x=0;x<width;x++){
            if(y>=32 && y<height-32 && x==1) x=width-1;
            if(pixel.Bgra[(y*width+x)*4+3]<32) continue;
            if((x<32 || x>=width-32) && (y<32 || y>=height-32)) corners++;
            if(x==0 || x==width-1 || y==0 || y==height-1) edges++;
        }
    }
    return (alphaMin,alphaMax,corners,edges);
}
async Task Handle(string originalManifest, JsonObject source){
    var dir = Path.GetDirectoryName(originalManifest)!;
    var field = Directory.GetParent(dir)!.FullName;
    string id = Path.GetFileNameWithoutExtension(originalManifest);
    var file = "originals/"+id+".png";
    Require(Value(source,"id")==id && Value(source,"file")==file, "Source id or path mismatch");
    var originals=Path.Combine(field,"originals");
    var original=Path.Combine(originals,id+".png");
    Require(NoLink(originalManifest) && NoLink(originals) && NoLink(original),"Link outside the isolation directory refused");
    using var pin = new FileStream(original,FileMode.Open,FileAccess.Read,FileShare.Read);
    string originalSha=Convert.ToHexStringLower(SHA256.HashData(pin));
    Require(SameDigest(Value(source,"imageSha256"),originalSha),"Original SHA-256 mismatch");
    var first=Inspect(File.ReadAllBytes(original),1024,1536);
    string newId = id+"-up-2x-tta";
    var up = Directory.CreateDirectory(Path.Combine(field,"upscaled")).FullName;
    Require(NoLink(up),"Unexpected linked upscale folder");
    string outFile=Path.Combine(up,newId+".png"), metadata=Path.Combine(dir,newId+".json");
    string rel="upscaled/"+newId+".png";
    void CheckOutput(JsonObject obj,string sha) {
        Require(Value(obj,"id")==newId && Value(obj,"kind")=="upscale" && Value(obj,"parent")==id &&
            Value(obj,"file")==rel && obj["batch"]?["id"]?.GetValue<string>()==batch &&
            Value(obj,"size")=="2048x3072" && Value(obj,"savedSize")=="2048x3072" &&
            Value(obj,"sourceSize")=="1024x1536" && Value(obj,"transport")=="realesrgan" &&
            obj["upscale"]?["scale"]?.GetValue<int>()==2 && obj["upscale"]?["tta"]?.GetValue<bool>()==true &&
            obj["costUsd"]?.GetValue<double>()==0 && !obj.ContainsKey("requestId") && !obj.ContainsKey("usage") &&
            JsonNode.DeepEquals(source["selection"],obj["selection"]) && Value(obj,"prompt")==Value(source,"prompt") &&
            SameDigest(Value(obj,"imageSha256"),sha), "Existing upscale metadata, origin or SHA-256 mismatch");
    }
    bool haveImage=File.Exists(outFile), haveMeta=File.Exists(metadata);
    Require((!haveImage||NoLink(outFile)) && (!haveMeta||NoLink(metadata)), "Linked target refused");
    var elapsed = Stopwatch.StartNew();
    byte[] png;
    if(haveImage && haveMeta) png=File.ReadAllBytes(outFile);
    else {
        Log("upscaling",id,new {field=Path.GetFileName(field)});
        using var timeout = new CancellationTokenSource(TimeSpan.FromMinutes(4));
        png=await Upscaler.Upscale(original,new UpscaleOptions(2,true),timeout.Token);
        if(haveImage)Require(Sha(png)==Sha(File.ReadAllBytes(outFile)),"Orphan output differs from fresh local render");
    }
    var pixels=Inspect(png,2048,3072);
    string digest=Sha(png);
    if(haveMeta) CheckOutput(ReadJson(metadata),digest);
    Require(NoLink(dir)&&NoLink(field)&&NoLink(up)&&NoLink(originalManifest),"Changed publication path");
    Require(JsonNode.DeepEquals(source,ReadJson(originalManifest)),"Original manifest changed during upscale");
    if(!haveImage) Publish(outFile,png);
    Require(Sha(File.ReadAllBytes(outFile))==digest,"Published PNG digest mismatch");
    if(!haveMeta) {
        var meta=source.DeepClone().AsObject();
        meta["kind"]="upscale"; meta["id"]=newId; meta["file"]=rel;
        meta["created"]=DateTime.Now.ToString("s"); meta["parent"]=id;
        meta["size"]="2048x3072"; meta["sourceSize"]="1024x1536"; meta["savedSize"]="2048x3072";
        meta["crop"]=null; meta["costUsd"]=0.0; meta["transport"]="realesrgan"; meta["imageSha256"]=digest;
        meta["upscale"]=new JsonObject { ["scale"]=2, ["tta"]=true };
        meta.Remove("usage"); meta.Remove("requestId");
        Publish(metadata,JsonSerializer.SerializeToUtf8Bytes(meta,options));
    }
    CheckOutput(ReadJson(metadata),digest);
    failed.Remove(originalManifest);
    results.Add(originalManifest);
    Log(haveImage&&haveMeta?"verified":"saved",id,new {field=Path.GetFileName(field),
        seconds=Math.Round(elapsed.Elapsed.TotalSeconds,2), bytes=png.Length, sha256=digest,
        alphaMin=pixels.low, alphaMax=pixels.high, cornerPixels=pixels.corners, edgePixels=pixels.edges,
        sourceCorners=first.corners, sourceEdges=first.edges});
}

Require(Directory.Exists(root)&&NoLink(root),"Isolation path unavailable");
var exe=Upscaler.Find()??throw new FileNotFoundException("No local Real-ESRGAN");
var fields = Directory.GetDirectories(root).Where(path=>NoLink(path)&&File.Exists(Path.Combine(path,"favorites.json"))).ToArray();
Require(fields.Length==(male ? 22 : 20),"Wrong set of fields");
Log("started",details:new{root,batch,fields=fields.Length,exe});
int idleDone=0;
while (!Stop()){
    bool finalPass=Done(), worked=false;
    var candidates = fields.Select(d=>Path.Combine(d,"manifests"))
        .Where(d=>Directory.Exists(d)&&NoLink(d))
        .SelectMany(d=>Directory.EnumerateFiles(d,"*.json"))
        .Where(f=>Regex.IsMatch(Path.GetFileName(f),@"^\d{3}-[a-zA-Z0-9_-]+\.json$") && !f.EndsWith("-up-2x-tta.json",StringComparison.OrdinalIgnoreCase))
        .OrderBy(f=>Path.GetFileName(f),StringComparer.Ordinal).ToList();
    foreach(string path in candidates) {
        if(Stop())break;
        if(results.Contains(path))continue;
        var last=failed.GetValueOrDefault(path);
        if(last.count>=3||last.retryAt>DateTime.UtcNow)continue;
        try {
            var json=ReadJson(path);
            if(Value(json,"kind")!="generate" || json["batch"]?["id"]?.GetValue<string>()!=batch)continue;
            worked=true;
            await Handle(path,json);
        }
        catch(Exception e) {
            int count=last.count+1;
            failed[path]=(count,DateTime.UtcNow.AddSeconds(count*4));
            Log(count>=3?"failed":"retry",Path.GetFileNameWithoutExtension(path),new{count,message=e.Message});
        }
    }
    if(Stop())break;
    bool pending=failed.Values.Any(v=>v.count<3);
    idleDone=finalPass&&!worked&&!pending?idleDone+1:0;
    if(idleDone>=2)break;
    if(!worked)await Task.Delay(1300);
}
Log(Stop()?"stopped":"complete",details:new{problems=failed.Keys.Select(Path.GetFileName).ToArray()});
return failed.Count==0?0:1;

namespace CatgirlsStudio.App.Studio {
    internal sealed record UpscaleOptions(int Scale,bool Tta);
    internal sealed class StudioException(string message) : Exception(message);
}
