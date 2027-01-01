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
var manifests = JsonSerializer.Deserialize<string[]>(File.ReadAllText(args[1]))!;
if (manifests.Length != 140) throw new Exception("Selection count");
var prompts = new HashSet<string>();
foreach(var path in manifests) {
    var m=JsonNode.Parse(File.ReadAllText(path))!;
    var raw=m["selection"]!;
    var selection=engine.SelectionRules.Restore(Selection.FromJson(JsonSerializer.SerializeToElement(raw), engine));
    var built=engine.Build(selection);
    if(!JsonNode.DeepEquals(raw,selection.ToJson()))throw new Exception("Selection drift: "+path);
    if(!built.Used.Contains("outfit") || !built.Text.Contains("exactly two garments") ||
       !built.Text.Contains("plain white full-coverage cotton bra") ||
       !built.Text.Contains("matching white mid-rise cotton briefs") ||
       built.Text.Contains("beneath the outfit") || built.Text.Contains("homewear"))
        throw new Exception("Wardrobe drift: "+path);
    if(selection.Values.GetValueOrDefault("faceShape")=="b275-oval") {
        if(!built.Used.Contains("faceShape") || built.Text!=m["prompt"]!.ToString())
            throw new Exception("Oval prompt changed: "+path);
        Console.WriteLine("Oval reproduces the API request exactly.");
    }
    prompts.Add(built.Text);
}
Console.WriteLine($"{manifests.Length} selections replayed, {prompts.Count} unique prompts, zero wardrobe conflicts.");

var start=engine.SelectionRules.Restore(Selection.FromJson(JsonSerializer.SerializeToElement(JsonNode.Parse(File.ReadAllText(manifests[0]))!["selection"]!), engine));
foreach(var (slot,id) in new[]{("legs","kneewhite"),("feet","sneakers"),("outer","cardigan"),("top","shirt")}){var change=start.Clone();change.Values["outfit."+slot]=id;Console.WriteLine(slot+" => "+string.Join(",",engine.EditRequest(start,change).Changes.Select(c=>c.Slot)));}
