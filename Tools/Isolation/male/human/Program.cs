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
    (ver, name) => File.ReadAllBytes(Path.Combine(data,"catalogs",ver,name)), new CatalogProfile(args[2],args[2]));
string Decode(byte[] b) => Encoding.UTF8.GetString(b).TrimStart('\uFEFF');
var catalog = Catalog.Load(Decode(src.Catalog), Decode(src.Prefabs));
using var package = PackagedCatgirlEngine.Open(files, Path.Combine(AppContext.BaseDirectory, "catgirl-engine"));
using var graph = WorkbenchGraph.Open(package.Identity.Library, src.Catalog,src.Outfits,src.Prefabs);
var outfit = new OutfitEngine(catalog, Decode(src.Outfits), graph);
StudioNpcBridge.Configure(catalog, graph, outfit.GraphModel);
var engine = new PromptEngine(catalog, outfit, graph);
var plan = JsonNode.Parse(File.ReadAllText(args[1]))!;
var seen = new HashSet<string>();
var translated = new HashSet<string>();
foreach(var field in plan["fields"]!.AsArray())
foreach(var item in field!["entries"]!.AsArray()){
    if (!seen.Add(item!["preview"]!.ToString())) continue;
    var raw = item["selection"]!.DeepClone();
    raw["values"]!["species"]="human";
    var sel=engine.SelectionRules.Restore(Selection.FromJson(JsonSerializer.SerializeToElement(raw), engine));
    if(!JsonNode.DeepEquals(raw,sel.ToJson())) throw new Exception("Drift: "+field["field"]);
    var result=engine.Build(sel);
    var text = result.Text;
    if (result.Used.Contains("ears") || result.Used.Contains("tail") ||
        System.Text.RegularExpressions.Regex.IsMatch(text,@"\b(tail|cat-girl|cat-man|cat ears|feline)\b",System.Text.RegularExpressions.RegexOptions.IgnoreCase))
        throw new Exception("Species leak: "+field["field"]+" "+item["id"]+" "+text);
    if (!text.Contains("An adult "+(args[2]=="male"?"man":"woman")+" with"))throw new Exception(text);
    translated.Add(text);
    if (seen.Count==1)Console.WriteLine(text.Substring(0,245));
}
Console.WriteLine($"{args[2]}: {translated.Count}/{seen.Count} unique human prompts, no other selection changes, no cat traits.");
