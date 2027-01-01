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
    (ver, name) => File.ReadAllBytes(Path.Combine(data,"catalogs",ver,name)), CatalogProfile.Default);
string Decode(byte[] b) => Encoding.UTF8.GetString(b).TrimStart('\uFEFF');
var catalog = Catalog.Load(Decode(src.Catalog), Decode(src.Prefabs));
using var package = PackagedCatgirlEngine.Open(files, Path.Combine(AppContext.BaseDirectory, "catgirl-engine"));
using var graph = WorkbenchGraph.Open(package.Identity.Library, src.Catalog,src.Outfits,src.Prefabs);
var outfit = new OutfitEngine(catalog, Decode(src.Outfits), graph);
StudioNpcBridge.Configure(catalog, graph, outfit.GraphModel);
var engine = new PromptEngine(catalog, outfit, graph);
var raw = JsonNode.Parse(File.ReadAllText(args[1]))!["selection"]!;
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
var old=JsonNode.Parse(File.ReadAllText(args[1]))!;
if (!JsonNode.DeepEquals(old["selection"],pilot.ToJson()))throw new Exception("Selection drift");
if(!control.Used.Contains("outfit") || !control.Used.Contains("faceShape"))throw new Exception("Main fields missing");
Console.WriteLine(control.Text);
File.WriteAllText(args[2],control.Text);
