// Invoke the installed Studio's own offline RGB and alpha upscaling pipeline.
using System.IO;
using System.Text.Json;
using System.Reflection;
using System.Security.Cryptography;

var studio=Path.GetFullPath(args[0]);
var assembly=Assembly.LoadFrom(Path.Combine(studio,"CatgirlsStudio.dll"));
Type FindType(string name)=>assembly.GetType("CatgirlsStudio.App.Studio."+name,true)!;
AppContext.SetData("APP_CONTEXT_BASE_DIRECTORY",studio+Path.DirectorySeparatorChar);
var up=FindType("Upscaler");
Console.WriteLine(up.GetMethod("Find")!.Invoke(null,null) ?? throw new FileNotFoundException("Real-ESRGAN not installed in Studio"));
var options=Activator.CreateInstance(FindType("UpscaleOptions"),[2,true])!;
foreach (var item in args.Skip(1)){
    var source=Path.GetFullPath(item);
    var target=Path.Combine(Path.GetDirectoryName(source)!,Path.GetFileNameWithoutExtension(source)+"-up-2x-tta.png");
    if(File.Exists(target))continue;
    var result=await (Task<byte[]>)up.GetMethod("Upscale")!.Invoke(null,[source,options,CancellationToken.None])!;
    await File.WriteAllBytesAsync(target,result);
    var metadata=new {kind="upscale",parent=Path.GetFileName(source),file=Path.GetFileName(target),
        provider=up.FullName,model="realesr-animevideov3",scale=2,tta=true,sha256=Convert.ToHexStringLower(SHA256.HashData(result)),
        sourceSHA256=Convert.ToHexStringLower(SHA256.HashData(await File.ReadAllBytesAsync(source)))};
    await File.WriteAllTextAsync(Path.ChangeExtension(target,".json"),JsonSerializer.Serialize(metadata,new JsonSerializerOptions{WriteIndented=true}));
    Console.WriteLine(target);
}
