using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using CatgirlsStudio.Core;
using CatgirlsStudio.Engine;

var data = Path.Combine(args[0], "data");
var files = new[] { "catalog.json", "prefabs.json", "outfits.json", "scene25.json" }
    .ToDictionary(name => name, name => File.ReadAllBytes(name == "scene25.json"
        ? Path.Combine(data, name) : Path.Combine(data, "scenes", "2.5", name)));
var basis = CatalogParts.Assemble(name => File.ReadAllBytes(Path.Combine(data,"catalogs","2.5",name)));
var src = CatalogExpansion.AssembleVersion(basis,
    (ver, name) => File.ReadAllBytes(Path.Combine(data,"catalogs",ver,name)), new CatalogProfile("male","male"));
string Decode(byte[] b) => Encoding.UTF8.GetString(b).TrimStart('\uFEFF');
var catalog = Catalog.Load(Decode(src.Catalog), Decode(src.Prefabs));
using var package = PackagedCatgirlEngine.Open(files, Path.Combine(AppContext.BaseDirectory, "catgirl-engine"));
using var graph = WorkbenchGraph.Open(package.Identity.Library, src.Catalog,src.Outfits,src.Prefabs);
var outfit = new OutfitEngine(catalog, Decode(src.Outfits), graph);
StudioNpcBridge.Configure(catalog, graph, outfit.GraphModel);
var engine = new PromptEngine(catalog, outfit, graph);
var raw = JsonNode.Parse(File.ReadAllText(args[1]))!;
raw["profile"]=new CatalogProfile("male","male").ToJson();
raw["values"]!.AsObject().Remove("bustSize");
raw["values"]!["chestShape"]="m275-flat";
raw["values"]!["facialHair"]="m275-shaved";
raw["values"]!["outfit.underTop"]="m-tank";
raw["values"]!["outfit.underBottom"]="m-boxer-briefs";
raw["texts"] = new JsonObject();
var edits = new Dictionary<string,string>{
    ["build"]="slender", ["hairStyle"]="build", ["hairShape"]="wolf",
    ["hairLength"]="long", ["hairDye"]="none", ["theme"]="none", ["ears"]="match", ["tail"]="fluffy",
    ["style"]="tvanime"
};
foreach(var (field, value) in edits) raw["values"]![field] = value;
Selection Load(JsonNode n) => engine.SelectionRules.Restore(Selection.FromJson(JsonSerializer.SerializeToElement(n),engine));
var pilot=Load(raw);
var control=engine.Build(pilot);
Console.WriteLine(control.Text);
Console.WriteLine(string.Join(" / ",control.Used.Where(k=>catalog.Vars.ContainsKey(k)).Select(k=>k+"="+catalog.Vars[k].Label)));
Console.WriteLine("Texts "+pilot.ToJson()["texts"]?.ToJsonString());
if(args.Length>2 && args[2]=="--check")return;
string[] axes = [
    "faceShape", "eyeShape", "browShape", "faceMark", "facialHair",
    "hairShape", "hairTexture", "bangs", "hairStyling", "sidelocks", "ahoge",
    "build", "height", "proportions", "chestShape", "gluteSize", "hipWidth",
    "waistShape", "thighThickness", "muscleDefinition", "shoulderWidth", "legProportion"
];
if (edits.Any(kv => pilot.Values[kv.Key]!=kv.Value) || pilot.Texts is not { Count: 0 }
    || !control.Used.Contains("hairLength") || !control.Text.Contains("long, fluffy wolf cut"))
    throw new Exception("The base selection did not survive the Studio round trip.");
var fields = new List<object>();
var unique = new HashSet<string> {control.Text};
foreach (string field in axes)
{
    var def=catalog.Vars[field];
    if(!control.Used.Contains(field) || def.Multi)throw new Exception("Not an active single-choice field: "+field);
    var entries = new List<object>();
    foreach (var option in def.Options.OrderBy(o=>o.Id==pilot.Values[field]?0:1))
    {
        bool isControl=option.Id==pilot.Values[field];
        var intended=pilot.Clone();
        intended.Values[field]=option.Id;
        var variant=Load(intended.ToJson());
        var result=engine.Build(variant);
        if(!result.Used.Contains("hairLength")){
            Console.WriteLine("Skipped due to inactive length: "+field+"/"+option.Id);
            continue;
        }
        if(!JsonNode.DeepEquals(intended.ToJson(),variant.ToJson()))throw new Exception("Unintended changes in "+field+"/"+option.Id);
        if(!result.Used.Contains(field) || result.Text.Contains("{{") || variant.Texts is not {Count:0})
            throw new Exception("Invalid prompt expansion in "+field+"/"+option.Id);
        if(isControl && result.Text!=control.Text)throw new Exception("Control mismatch");
        if(!isControl && !unique.Add(result.Text))throw new Exception("Duplicate prompt in "+field+"/"+option.Id);
        entries.Add(new {id=option.Id,label=option.Pt,isControl,selection=variant.ToJson(),preview=result.Text});
    }
    Console.WriteLine($"{field} | {def.Label} | alternatives: {entries.Count-1}");
    fields.Add(new {field,label=def.Label,entries});
}
Console.WriteLine($"Unique including control: {unique.Count}");
var dataSet=new {pilot=pilot.ToJson(),fields};
File.WriteAllText(args[2],JsonSerializer.Serialize(dataSet));
