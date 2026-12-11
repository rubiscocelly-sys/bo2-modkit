// SnowExtract: minimal CUE4Parse CLI for Snowbreak (personal use).
// usage:
//   SnowExtract list   <paksDir> <regex> [--aes 0x..]
//   SnowExtract export <paksDir> <regex> <outDir> [--aes 0x..]
using System.Text.RegularExpressions;
using CUE4Parse.Compression;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Versions;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse_Conversion;
using CUE4Parse_Conversion.Options;

if (args.Length < 3) { Console.WriteLine("usage: list|export <paksDir> <regex> [outDir] [--aes KEY]"); return 1; }
string mode = args[0], dir = args[1]; var rx = new Regex(args[2], RegexOptions.IgnoreCase);
string? outDir = mode is "export" or "json" or "raw" ? args[3] : null;
string? aes = null; var game = EGame.GAME_Snowbreak; EGame? parseGame = null;
for (int i = 0; i < args.Length - 1; i++) {
    if (args[i] == "--aes") aes = args[i + 1];
    if (args[i] == "--game") game = Enum.Parse<EGame>(args[i + 1]);
    if (args[i] == "--parse-game") parseGame = Enum.Parse<EGame>(args[i + 1]);
}

var toolDir = AppContext.BaseDirectory;
var oodlePath = Path.Combine(toolDir, OodleHelper.OodleFileName);
if (!File.Exists(oodlePath)) OodleHelper.DownloadOodleDll(ref oodlePath);
OodleHelper.Initialize(oodlePath);

var provider = new DefaultFileProvider(dir, SearchOption.AllDirectories, new VersionContainer(game), StringComparer.OrdinalIgnoreCase);
provider.Initialize();
provider.Mount();
var key = aes != null ? new FAesKey(aes) : new FAesKey(new byte[32]);
provider.SubmitKey(new FGuid(), key);
provider.PostMount();
foreach (var v in provider.UnloadedVfs.Take(3)) Console.Error.WriteLine($"unloaded: {v.Name} enc={v.IsEncrypted} ver={v.Game}");
Console.Error.WriteLine($"mounted {provider.MountedVfs.Count}, unloaded {provider.UnloadedVfs.Count}, files {provider.Files.Count}");

if (parseGame != null) provider.Versions.Game = parseGame.Value;
var hits = provider.Files.Where(kv => rx.IsMatch(kv.Key)).OrderBy(kv => kv.Key).ToList();
if (mode == "list") {
    foreach (var kv in hits) Console.WriteLine($"{kv.Key}\t{kv.Value.Size}\t{(kv.Value as CUE4Parse.UE4.VirtualFileSystem.VfsEntry)?.Vfs.Name}");
    return 0;
}
if (mode == "raw") {    // save raw file bytes (txt/csv settings etc.)
    Directory.CreateDirectory(outDir!);
    foreach (var kv in hits) {
        try { var dst = Path.Combine(outDir!, kv.Key.Replace('/', '_')); File.WriteAllBytes(dst, provider.SaveAsset(kv.Key)); Console.WriteLine("OK  " + dst); }
        catch (Exception e) { Console.WriteLine($"ERR {kv.Key}: {e.Message}"); }
    }
    return 0;
}
if (mode == "json") {   // dump every export's properties (blueprints, data assets...)
    Directory.CreateDirectory(outDir!);
    foreach (var kv in hits) {
        if (!kv.Key.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)) continue;
        try {
            var txt = Newtonsoft.Json.JsonConvert.SerializeObject(provider.LoadPackage(kv.Value).GetExports(), Newtonsoft.Json.Formatting.Indented);
            var dst = Path.Combine(outDir!, kv.Key.Replace('/', '_').Replace(".uasset", ".json"));
            File.WriteAllText(dst, txt); Console.WriteLine("OK  " + dst);
        } catch (Exception e) { Console.WriteLine($"ERRPKG {kv.Key}: {e.Message}"); }
    }
    return 0;
}

var opts =new ExportOptions(meshFormat: EMeshFormat.Gltf2, textureFormat: ETextureFormat.Png, exportMaterials: true, exportMorphTargets: true);
Directory.CreateDirectory(outDir!);
var session = new ExportSession(null);
foreach (var kv in hits) {
    if (!kv.Key.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)) continue;
    try { foreach (var obj in provider.LoadPackage(kv.Value).GetExports()) { try { session.Add(obj); } catch (Exception e) { Console.WriteLine($"SKIP {obj.ExportType} {obj.Name}: {e.Message}"); } } }
    catch (Exception e) { Console.WriteLine($"ERRPKG {kv.Key}: {e.Message}"); }
}
var res = await session.RunAsync(outDir!, opts, null, CancellationToken.None);
foreach (var r in res) Console.WriteLine((r.Success ? "OK  " : "ERR ") + r.ObjectPath + " -> " + string.Join(";", r.DiskFilePaths ?? new List<string>()) + (r.Error != null ? " | " + r.Error.Message : ""));
return 0;
