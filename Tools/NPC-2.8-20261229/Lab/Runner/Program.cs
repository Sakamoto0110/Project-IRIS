using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using CatgirlsStudio.App.Studio;
using CatgirlsStudio.Core;

if (args.Length == 0 || args[0] is "--help" or "-h")
{
    Console.WriteLine("Commands: inspect | upscale ID ... | run PLAN FROM TO");
    Console.WriteLine("The run command sends paid requests. Use only with explicit authorization.");
    return;
}
var settings=JsonNode.Parse(File.ReadAllText("experiment.json"))!;
var studio=Environment.GetEnvironmentVariable("IRIS_STUDIO") ?? settings["studio"]?.GetValue<string>() ??
    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "dev", "CatgirlsWorkspace", "CatgirlsStudio");
var max=Math.Min(50,settings["maxApiRequests"]!.GetValue<int>());
var encoder=new JsonSerializerOptions(JsonSerializerOptions.Default){WriteIndented=true,Encoder=System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping};
string Hash(byte[] bytes)=>Convert.ToHexStringLower(SHA256.HashData(bytes));
void Store(string path,JsonObject node){
    var payload=node.ToJsonString(encoder);
    File.WriteAllText(path+".pending",payload);
    File.Move(path+".pending",path);
}
async Task Upscale(string id,string path){
    if(!Regex.IsMatch(id,@"^[A-Za-z0-9_-]+$"))throw new InvalidDataException("Invalid image ID");
    var target="upscaled/"+id+".png";var proof="evidence/real-esrgan/"+id+".json";
    if(File.Exists(target)&&File.Exists(proof))return;
    var src=Png.Read(path);
    var paired=ImageOps.MinAlpha(src.Bgra)<255;
    var rec=new JsonObject {["started"]=DateTimeOffset.Now,["input"]=Hash(File.ReadAllBytes(path)),["alpha"]=paired,
        ["model"]="realesr-animevideov3",["scale"]=2,["tta"]=true,["tile"]=256};
    var tmp=Directory.CreateDirectory(Path.GetFullPath("cache/tta/"+id)).FullName;
    var modelDir=Path.Combine(studio,"tools/bin/realesrgan-ncnn-vulkan");
    var exe=Path.Combine(modelDir,"realesrgan-ncnn-vulkan.exe");
    var logFile="evidence/real-esrgan/"+id+".log";
    async Task<Pixels> Pass(string label,byte[] data){
        var file=Path.Combine(tmp,label+".png");var dest=Path.Combine(tmp,label+"-x2.png");
        File.WriteAllBytes(file,data);
        var start=new ProcessStartInfo(exe){UseShellExecute=false,CreateNoWindow=true,RedirectStandardError=true,RedirectStandardOutput=true};
        foreach(var arg in new[]{"-i",file,"-o",dest,"-m",Path.Combine(modelDir,"models"),"-n","realesr-animevideov3","-s","2","-f","png","-x","-t","256"})start.ArgumentList.Add(arg);
        using var proc=Process.Start(start)!;
        var err=proc.StandardError.ReadToEndAsync();var stdout=proc.StandardOutput.ReadToEndAsync();
        using var timeout=new CancellationTokenSource(TimeSpan.FromMinutes(5));
        try{await proc.WaitForExitAsync(timeout.Token);}catch{if(!proc.HasExited)proc.Kill(true);throw;}
        File.AppendAllText(logFile,label+": "+string.Join(" ",start.ArgumentList)+"\n"+await stdout+"\n"+await err+"\n");
        if(proc.ExitCode!=0||!File.Exists(dest))throw new Exception("Real-ESRGAN pass failed on "+id);
        var pixels=Png.Read(dest);
        if(pixels.Width!=2*src.Width||pixels.Height!=2*src.Height)throw new Exception("Unexpected upscaled dimensions");
        File.Delete(file);File.Delete(dest);
        return pixels;
    }
    if(paired&&ImageOps.MaxAlpha(src.Bgra)<255)ImageOps.CleanAlpha(src.Bgra);
    var rgb=await Pass("rgb",paired?Png.Encode(new Pixels(ImageOps.Bleed(src.Bgra,src.Width,src.Height),src.Width,src.Height)):File.ReadAllBytes(path));
    var matte=paired ? await Pass("alpha",Png.Encode(new Pixels(ImageOps.AlphaAsGray(src.Bgra),src.Width,src.Height))) : null;
    var combined=matte!=null ? ImageOps.Merge(rgb.Bgra,matte.Bgra) : rgb.Bgra;
    var png=Png.Encode(new Pixels(combined,rgb.Width,rgb.Height));
    rec["output"]=Hash(png);rec["end"]=DateTimeOffset.Now;rec["width"]=rgb.Width;rec["height"]=rgb.Height;
    File.WriteAllBytes(target+".tmp",png);File.Move(target+".tmp",target);
    Store(proof,rec);
    Console.WriteLine($"{DateTime.Now:T} TTA {id} {rgb.Width}x{rgb.Height}");
}

if(args[0]=="inspect"){
    Console.WriteLine($"Configured Studio image client: {new OpenAiImages().HasKey}. Reserved calls: {Directory.GetFiles("requests","*.json").Length}/{max}.");return;
}
if(args[0]=="upscale"){foreach(var id in args.Skip(1))await Upscale(id,"generated/"+id+".png");return;}
if(args.Length!=4||args[0]!="run")throw new ArgumentException("Choose explicit run range");
var startNo=int.Parse(args[2]);var last=int.Parse(args[3]);
if(startNo<1||last<startNo||last>max) throw new InvalidDataException("Outside allowance");
var plans=JsonNode.Parse(File.ReadAllText(args[1]))!.AsArray();
var source=File.ReadAllBytes("sources/A09.png");
var sourceHash=Hash(source);
if(!string.Equals(sourceHash,settings["sourceSha256"]!.ToString(),StringComparison.OrdinalIgnoreCase))throw new Exception("Unexpected reference");
var api=new OpenAiImages();
if(!api.HasKey)throw new InvalidOperationException("No Studio API key configured");
using var runnerLock=new FileStream("sessions/runner.lock",FileMode.OpenOrCreate,FileAccess.Write,FileShare.None);
var gate=new SemaphoreSlim(2);
var gpu=new SemaphoreSlim(1);
var tasks=new List<Task>();
var prior=Directory.GetFiles("requests","*.json").Select(f=>JsonNode.Parse(File.ReadAllText(f))!["id"]!.ToString()).ToHashSet();
var lastStarted=DateTime.UtcNow.AddMinutes(-2);
var halt=false;
foreach(var index in Enumerable.Range(startNo,last-startNo+1)){
    if(File.Exists("sessions/stop")||halt)break;
    var plan=plans.Single(row=>row!["seq"]!.GetValue<int>()==index)!;
    var id=plan["id"]!.GetValue<string>();
    if(!Regex.IsMatch(id,@"^[A-Za-z0-9_-]+$"))throw new InvalidDataException(id);
    var ticket=$"requests/{index:D2}.json";
    if(File.Exists(ticket)||!prior.Add(id))continue;
    await gate.WaitAsync();
    var remainder=TimeSpan.FromSeconds(15)-(DateTime.UtcNow-lastStarted);
    if(remainder>TimeSpan.Zero)await Task.Delay(remainder);
    if(File.Exists("sessions/stop")||halt){gate.Release();break;}
    if(Directory.GetFiles("requests","*.json").Length>=max)throw new Exception("Reached hard cap");
    lastStarted=DateTime.UtcNow;
    tasks.Add(One(plan,id,ticket));
}
await Task.WhenAll(tasks);
async Task One(JsonNode plan,string id,string ticket){
    try{
        string prompt=plan["prompt"]!.ToString(),background=plan["background"]!.ToString();
        if(background!="transparent"&&background!="opaque")throw new ArgumentException("Invalid background");
        var model="gpt-image-2.6-sunburst";var size="1024x1536";var quality="xhigh";
        var data=new JsonObject {["model"]=model,["size"]=size,["quality"]=quality,["background"]=background,["output_format"]="png",
            ["prompt"]=prompt,["n"]=1,["images"]=new JsonArray(new JsonObject{["image_url"]="data:image/png;base64,"+Convert.ToBase64String(source)})};
        var meta=new JsonObject{["id"]=id,["sent"]=DateTimeOffset.Now,["plan"]=plan.DeepClone(),["endpoint"]="images/edits",["model"]=model,["size"]=size,["quality"]=quality,["background"]=background,["source"]="A09",["sourceSha256"]=sourceHash};
        Store(ticket,meta);
        Console.WriteLine($"{DateTime.Now:T} dispatch {id}");
        try{
            var r=await api.PostAsync("edits",data,CancellationToken.None);
            var png=r.Images.Single();
            var dim=Png.SizeOf(png);meta["requestId"]=r.RequestId;meta["usage"]=r.Usage?.DeepClone();meta["estimateUsd"]=Pricing.CostOf(r.Usage);
            meta["returned"]=DateTimeOffset.Now;meta["sha256"]=Hash(png);meta["status"]="saved";
            File.WriteAllBytes("generated/"+id+".png.tmp",png);File.Move("generated/"+id+".png.tmp","generated/"+id+".png");
            Store("manifests/"+id+".json",meta);
            Console.WriteLine($"{DateTime.Now:T} received {id} {dim}");
        }catch(Exception ex){
            var msg=Regex.Replace(ex.Message,@"sk-[a-zA-Z0-9_.*-]{5,}","[redacted]");
            if(msg.Contains("crédito")||msg.Contains("Chave")||msg.Contains("chave")||msg.Contains("saldo"))halt=true;
            meta["error"]=msg;meta["status"]="failed";Store("manifests/"+id+".json",meta);
            Console.WriteLine($"{DateTime.Now:T} failure {id}: {msg}");return;
        }
        await gpu.WaitAsync();
        try{await Upscale(id,"generated/"+id+".png");}
        catch(Exception e){Console.WriteLine($"Local upscale failure {id}: {e.Message}");halt=true;}
        finally{gpu.Release();}
    }finally{gate.Release();}
}
