using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Net.Http;
using System.Security.Cryptography;
using System.IO;
using System.Reflection;
using CatgirlsStudio.App.Studio;
if (args.Length < 5)
    throw new ArgumentException("Expected STAGE ROOT CAP INTERVAL_MS WORKERS. Set CAP to zero for validation.");
var stage=Path.GetFullPath(args[0]);
var root=Path.GetFullPath(args[1]);
var cap=int.Parse(args[2]);
var interval=int.Parse(args[3]);
var workers=int.Parse(args[4]);
if (workers < 1 || cap < 0) throw new ArgumentException("Invalid workers or cap");
if (cap > 0 && args[^1] != "--submit")
    throw new ArgumentException("A positive cap requires explicit --submit for a paid run.");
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
var data=Read(Path.Combine(stage,"validated.json"));
var pilot=Read(Path.Combine(root,"pilot.json"));
if(!JsonNode.DeepEquals(pilot,data["pilot"]))throw new InvalidDataException("Wrong pilot");
var plans=new List<(string Folder,string Id,int N,JsonObject Body,JsonObject Meta)>();
foreach(var part in data["fields"]!.AsArray()){
    var field=part!["field"]!.ToString();
    var label=part["label"]!.ToString();
    var folder=Path.GetFullPath(Path.Combine(root,label));
    if(Path.GetDirectoryName(folder)!=root || (File.GetAttributes(folder)&FileAttributes.ReparsePoint)!=0) throw new Exception("Unexpected destination");
    var saved=Read(Path.Combine(folder,"favorites.json")).AsArray();
    var entries=part["entries"]!.AsArray();
    if(saved.Count!=entries.Count)throw new Exception("Favorite count mismatch");
    for(int i=0;i<entries.Count;i++){
        var e=entries[i]!;
        var s=e["selection"]!;
        var option=e["id"]!.ToString();
        var expected=pilot.DeepClone();
        expected["values"]![field]=option;
        if(!JsonNode.DeepEquals(s,saved[i]!["selection"])||!JsonNode.DeepEquals(s,expected))throw new Exception("Selection mismatch");
        if(i==0&&e["isControl"]!.GetValue<bool>())continue;
        if(e["isControl"]!.GetValue<bool>() || JsonNode.DeepEquals(s,pilot))throw new Exception("Control reached");
        int n=plans.Count+1;
        string id=$"{n:000}-{field}-{option}";
        string prompt=e["preview"]!.ToString();
        if(!Regex.IsMatch(id,@"^[a-zA-Z0-9-]+$")||!prompt.Contains("An adult cat-girl")||!prompt.Contains("Fully transparent background"))throw new InvalidDataException(id);
        var body=new JsonObject { ["model"]="gpt-image-2.6-sunburst",["prompt"]=prompt,["quality"]="xhigh",["size"]="1024x1536",["background"]="transparent",["output_format"]="png",["n"]=1 };
        var meta=new JsonObject { ["kind"]="generate",["id"]=id,["file"]="originals/"+id+".png",["catalogVersion"]="2.75",["selection"]=s.DeepClone(),
            ["batch"]=new JsonObject{["id"]="iris-isolation-01",["item"]=n,["label"]=label+" · "+e["label"]!.ToString()},
            ["isolation"]=new JsonObject{["field"]=field,["option"]=option,["position"]=i,["baseline"]=pilot["values"]![field]!.ToString()}};
        foreach(var key in new[]{"model","prompt","size","background","quality"})meta[key]=body[key]!.DeepClone();
        plans.Add((folder,id,n,body,meta));
    }
}
if(plans.Count!=140||plans.Select(p=>p.Body["prompt"]!.ToString()).Distinct().Count()!=140 || cap>140 ||interval<500||workers>10)throw new Exception("Unexpected plan");
Log($"Validated {plans.Count} unique prompts. Destination: {root}");
if(cap==0)return;
var getKey=typeof(OpenAiImages).GetMethod("ReadKey",BindingFlags.NonPublic|BindingFlags.Static)!.CreateDelegate<Func<string?>>();
if(!new OpenAiImages().HasKey)throw new Exception("Missing Studio key");
string Clean(string message){
    if(getKey() is {Length:>5} key)message=message.Replace(key,"[redacted]");
    return Regex.Replace(message,@"sk-[a-zA-Z0-9_.*-]{5,}","[redacted]");
}
using var gate=new SemaphoreSlim(workers);
var tasks=new List<Task>();
DateTime next=DateTime.UtcNow;
var cool=new Cooldown();
bool Stopped()=>File.Exists(stop)||cool.Abort;
foreach(var plan in plans.Take(cap)){
    if(Stopped())break;
    string token=Path.Combine(sent,plan.Id+".txt");
    string manifest=Path.Combine(plan.Folder,"manifests",plan.Id+".json");
    string png=Path.Combine(plan.Folder,"originals",plan.Id+".png");
    string failure=Path.Combine(plan.Folder,"Failed",plan.Id+".json");
    if(File.Exists(token)||File.Exists(manifest)||File.Exists(png)||File.Exists(failure))continue;
    await gate.WaitAsync();
    while(!Stopped()&&(DateTime.UtcNow<next||cool.Blocked))await Task.Delay(250);
    if(Stopped()){gate.Release();break;}
    Directory.CreateDirectory(Path.GetDirectoryName(manifest)!);
    Directory.CreateDirectory(Path.GetDirectoryName(png)!);
    Write(token,Encoding.UTF8.GetBytes(DateTimeOffset.Now.ToString("O")+" "+Hash(Encoding.UTF8.GetBytes(plan.Body.ToJsonString()))));
    next=DateTime.UtcNow.AddMilliseconds(cool.Limited?12500:interval);
    tasks.Add(Submit(plan.Id,plan.Body,plan.Meta,png,manifest,failure));
}
await Task.WhenAll(tasks);
Log($"Finished dispatch pass, {tasks.Count} tasks. Stopped={Stopped()}");
async Task Submit(string id,JsonObject body,JsonObject meta,string pngPath,string manifest,string failure){
    try {
        meta["started"]=DateTimeOffset.Now.ToString("O");
        for(int attempt=1;attempt<=4;attempt++){
            using var hook=new Capture();
            using var http=new HttpClient(hook){Timeout=TimeSpan.FromMinutes(5.5)};
            var api=new OpenAiImages(http,getKey);
            try{
                Log($"Start {id} attempt {attempt}");
                var response=await api.PostAsync("generations",body,CancellationToken.None);
                var bytes=response.Images.Single();
                Write(pngPath,bytes);
                var dims=Png.SizeOf(bytes);
                meta["created"]=DateTime.Now.ToString("s"); meta["status"]=hook.Status;meta["requestId"]=response.RequestId;
                meta["usage"]=response.Usage?.DeepClone(); meta["costUsd"]=Pricing.CostOf(response.Usage);
                meta["savedSize"]=$"{dims.Width}x{dims.Height}";meta["imageSha256"]=Hash(bytes);
                if(Hash(File.ReadAllBytes(pngPath))!=meta["imageSha256"]!.ToString())throw new IOException("Output digest mismatch");
                Json(manifest,meta);
                Log($"OK {id} {meta["savedSize"]} USD {meta["costUsd"]} {hook.Limits}");
                return;
            }catch(Exception err){
                JsonNode? provider=null;
                if(hook.Raw is {} raw)try{provider=JsonNode.Parse(Clean(raw))?["error"]?.DeepClone();}catch{}
                string code=provider?["code"]?.ToString()??err.GetType().Name;
                string message=provider?["message"]?.ToString()??Clean(err.Message);
                bool throttle=hook.Status==429 && code=="rate_limit_exceeded";
                if(throttle&&attempt<4&&!Stopped()){
                    cool.Limited=true; cool.Pause(62);
                    Log($"Throttled {id} before generation. Waiting {hook.Limits}");
                    do{await Task.Delay(1000);}while(cool.Blocked&&!Stopped());
                    if(!Stopped()){await cool.PrepareResend();continue;}
                }
                if(hook.Status is 401 or 403||hook.Status==429&&!throttle||hook.Status==400&&code!="moderation_blocked"&&code!="content_policy_violation"||hook.Status==200||hook.Status==null)cool.Abort=true;
                var report=new JsonObject{["error"]=message,["status"]=hook.Status,["code"]=code,["requestId"]=hook.RequestId,["providerError"]=provider,["created"]=DateTime.Now.ToString("s")};
                foreach(var kv in meta)report.TryAdd(kv.Key,kv.Value?.DeepClone());
                Directory.CreateDirectory(Path.GetDirectoryName(failure)!);
                Write(failure,Encoding.UTF8.GetBytes("{"+report.ToJsonString(pretty)[1..].TrimStart()));
                Log($"FAIL {id} {hook.Status} {code} {hook.Limits}");
                return;
            }
        }
    } finally {gate.Release();}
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
internal class Cooldown{
    public volatile bool Abort, Limited;
    private long until;
    public bool Blocked => DateTime.UtcNow.Ticks < Interlocked.Read(ref until);
    private readonly SemaphoreSlim singleton=new(1); private DateTime nextStart=DateTime.MinValue;
    public async Task PrepareResend(){
        await singleton.WaitAsync();
        try{
            while(DateTime.UtcNow<nextStart||Blocked)await Task.Delay(250);
            nextStart=DateTime.UtcNow.AddSeconds(12.5);
            Pause(14);
        } finally { singleton.Release(); }
    }
    public void Pause(int seconds)=>Interlocked.Exchange(ref until,DateTime.UtcNow.AddSeconds(seconds).Ticks);
}
