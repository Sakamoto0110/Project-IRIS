using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Net.Http;
using System.Security.Cryptography;
using System.IO;
using System.Reflection;
using CatgirlsStudio.App.Studio;
if (args.Length != 4 || args[2] != "remaining-44" || args[3] != "--submit")
    throw new ArgumentException("Paid replay requires STAGE ROOT remaining-44 --submit");
var stage=Path.GetFullPath(args[0]);
var root=Path.GetFullPath(args[1]);
var sent=Directory.CreateDirectory(Path.Combine(stage,"sent")).FullName;
string stop=Path.Combine(stage,"stop-api.txt");
var pretty=new JsonSerializerOptions(JsonSerializerOptions.Default){WriteIndented=true,Encoder=System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping};
void Write(string name,byte[] bytes) {
    using(var stream=new FileStream(name+".pending",FileMode.CreateNew,FileAccess.Write,FileShare.None)){
        stream.Write(bytes); stream.Flush(true);
    }
    File.Move(name+".pending",name);
}
void Json(string name,JsonNode node)=>Write(name,Encoding.UTF8.GetBytes(node.ToJsonString(pretty)));
JsonNode Read(string p)=>JsonNode.Parse(File.ReadAllBytes(p))!;
string Hash(byte[] bytes)=>Convert.ToHexStringLower(SHA256.HashData(bytes));
var logger=new object();
void Log(string message){
    lock(logger){
        var text=$"{DateTime.Now:HH:mm:ss} {message}";
        File.AppendAllText(Path.Combine(stage,"api.log"),text+Environment.NewLine);
        Console.WriteLine(text);
    }
}
var plan=Read(Path.Combine(stage,"plan.json")).AsArray();
string[] ids=["015-eyeShape-b275-narrow-r1", "017-browShape-b275-level-r1", "021-browShape-b275-thin-r1", "025-faceMark-mole-r1", "026-faceMark-freckles-r1", "027-faceMark-rosy-r1", "030-faceMark-b275-brow-r1", "031-faceMark-b275-cheek-r1", "032-faceMark-b275-chin-r1", "034-hairShape-straight-r1", "035-hairShape-wavy-r1", "042-hairShape-ponytail-r1", "043-hairShape-lowponytail-r1", "045-hairShape-highbun-r1", "046-hairShape-lowbun-r1", "048-hairShape-sidebraid-r1", "050-hairShape-b275-center-r1", "051-hairShape-b275-asymmetric-r1", "052-hairShape-b275-twists-r1", "053-hairShape-b275-braids-r1", "059-hairShape-ringlets-r1", "060-hairShape-sideponytail-r1", "062-hairShape-crown-r1", "071-hairTexture-b275-spring-r1", "078-bangs-side-r1", "084-bangs-b275-diagonal-r1", "085-hairStyling-flipped-r1", "087-hairStyling-overshoulder-r1", "090-hairStyling-sleekback-r1", "094-sidelocks-braided-r1", "096-ahoge-single-r1", "097-ahoge-double-r1", "099-height-notset-r1", "103-height-b275-towering-r1", "110-bustSize-large-r1", "111-gluteSize-notset-r1", "117-waistShape-notset-r1", "120-waistShape-b275-round-r1", "122-thighThickness-notset-r1", "123-thighThickness-medium-r1", "131-shoulderWidth-notset-r1", "133-shoulderWidth-wide-r1", "134-shoulderWidth-b275-compact-r1", "139-legProportion-b275-compact-r1"];
if(plan.Count!=44)throw new Exception("44 distinct selections only");
var limit=new SemaphoreSlim(1);
var getKey=typeof(OpenAiImages).GetMethod("ReadKey",BindingFlags.NonPublic|BindingFlags.Static)!.CreateDelegate<Func<string?>>();
if(!new OpenAiImages().HasKey||Upscaler.Find()==null)throw new Exception("Missing Studio setup");
var pending = new List<Task>();
var capacity=new SemaphoreSlim(8);
foreach(var item in plan){
    var m=item!["meta"]!.AsObject();
    string id=m["id"]!.ToString();
    var folder=Path.GetFullPath(Path.Combine(root,item["field"]!.ToString()));
    if(!ids.Contains(id)||Path.GetDirectoryName(folder)!=root||(File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0)throw new Exception("Wrong destination");
    var stem=m["comparison"]!["sourceId"]!.ToString();
    var origin=Read(Path.Combine(folder,"manifests",stem+".json"));
    if(stem+"-r1"!=id||!JsonNode.DeepEquals(m["selection"],origin["selection"])||m["prompt"]!.ToString()==origin["prompt"]!.ToString())throw new Exception("Bad plan");
    if(!m["prompt"]!.ToString().Contains("An adult cat-girl")||m["batch"]!["id"]!.ToString()!="iris-isolation-wardrobe-02")throw new Exception("Bad setup");
    if(File.Exists(Path.Combine(folder,"originals",id+".png"))||File.Exists(Path.Combine(folder,"Failed",id+".json"))||File.Exists(Path.Combine(sent,id+".txt")))continue;
    if(pending.Count>0)await Task.Delay(6500);
    await capacity.WaitAsync();
    if(File.Exists(stop))break;
    Write(Path.Combine(sent,id+".txt"),Encoding.UTF8.GetBytes(DateTimeOffset.Now.ToString("O")));
    pending.Add(SendOne(folder,id,m));
}
await Task.WhenAll(pending);
Log($"Finished {pending.Count} requests");
async Task SendOne(string folder,string id,JsonObject m){
    try{ await Run(folder,id,m); }finally{capacity.Release();}
}
async Task Run(string folder,string id,JsonObject m){
    var body=new JsonObject{["n"]=1,["output_format"]="png"};
    foreach(var key in new[]{"model","prompt","quality","size","background"}) body[key]=m[key]!.DeepClone();
    using var hook=new Capture();
    using var client=new HttpClient(hook){Timeout=TimeSpan.FromMinutes(5.5)};
    var api=new OpenAiImages(client,getKey);
    Log("Sending "+id);
    m["started"]=DateTimeOffset.Now.ToString("O");
    ApiResult result;
    try{
        result=await api.PostAsync("generations",body,CancellationToken.None);
    }catch(Exception ex){
        string Clean(string s)=>Regex.Replace(s.Replace(getKey()!,"[redacted]"),@"sk-[a-zA-Z0-9_.*-]{5,}","[redacted]");
        JsonNode? err=null;
        try{err=JsonNode.Parse(Clean(hook.Raw??"{}"))?["error"]?.DeepClone();}catch{}
        var f=new JsonObject{["error"]=err?["message"]?.ToString()??Clean(ex.Message),["status"]=hook.Status,["requestId"]=hook.RequestId,["providerError"]=err};
        foreach(var kv in m)f.TryAdd(kv.Key,kv.Value?.DeepClone());
        string failed=Directory.CreateDirectory(Path.Combine(folder,"Failed")).FullName;
        Write(Path.Combine(failed,id+".json"),Encoding.UTF8.GetBytes("{"+f.ToJsonString(pretty)[1..].TrimStart()));
        if(hook.Status is 401 or 403 or 429 || hook.Status is null)File.WriteAllText(stop,"Review transport or quota");
        Log($"Failed {id} {hook.Status} {err?["code"]}");
        return;
    }
    var bytes=result.Images.Single();
    var path=Path.Combine(folder,"originals",id+".png");
    Write(path,bytes);
    m["created"]=DateTime.Now.ToString("s");m["requestId"]=result.RequestId;m["usage"]=result.Usage?.DeepClone();m["costUsd"]=Pricing.CostOf(result.Usage);m["status"]=hook.Status;
    var size=Png.SizeOf(bytes);
    m["savedSize"]=$"{size.Width}x{size.Height}";m["imageSha256"]=Hash(bytes);
    if(Hash(File.ReadAllBytes(path))!=Hash(bytes))throw new Exception(id);
    Json(Path.Combine(folder,"manifests",id+".json"),m);
    Log($"Saved {id} {m["savedSize"]} USD {m["costUsd"]}");
    await limit.WaitAsync();
    try{
        string big=id+"-up-2x-tta";
        byte[] pixels=await Upscaler.Upscale(path,new UpscaleOptions(2,true),CancellationToken.None);
        var file=Path.Combine(folder,"upscaled",big+".png");
        var dim=Png.SizeOf(pixels);
        if(dim.Width!=2048||dim.Height!=3072)throw new Exception("Bad enlargement");
        Write(file,pixels);
        if(Hash(File.ReadAllBytes(file))!=Hash(pixels))throw new Exception(big);
        var up=m.DeepClone().AsObject();
        up["kind"]="upscale";up["id"]=big;up["parent"]=id;up["file"]="upscaled/"+big+".png";up["imageSha256"]=Hash(pixels);
        up["transport"]="realesrgan";up["sourceSize"]="1024x1536";up["size"]="2048x3072";up["savedSize"]="2048x3072";
        up["created"]=DateTime.Now.ToString("s");up["upscale"]=new JsonObject{["scale"]=2,["tta"]=true};up["costUsd"]=0;
        up.Remove("requestId");up.Remove("usage");
        Json(Path.Combine(folder,"manifests",big+".json"),up);
        Log($"Verified {big}");
    }finally{limit.Release();}
}
internal class Capture():DelegatingHandler(new HttpClientHandler{AllowAutoRedirect=false}){
    public int? Status;
    public string? RequestId,Raw,Limits;
    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage req,CancellationToken ct){
        var reply=await base.SendAsync(req,ct);
        Status=(int)reply.StatusCode;
        RequestId=reply.Headers.TryGetValues("x-request-id",out var ids)?ids.FirstOrDefault():null;
        Limits=string.Join(" ",reply.Headers.Where(kv=>kv.Key.StartsWith("x-ratelimit-",StringComparison.OrdinalIgnoreCase)).Select(kv=>kv.Key[12..]+"="+string.Join(",",kv.Value)));
        if(!reply.IsSuccessStatusCode)Raw=await reply.Content.ReadAsStringAsync(ct);
        return reply;
    }
}
namespace CatgirlsStudio.App.Studio { internal sealed record UpscaleOptions(int Scale,bool Tta); }
