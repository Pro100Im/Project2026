// The bestiary draws unknown enemies as sprites tinted black, there an alpha of 254 inside a figure shows the paper.
// BC7 loses that level in every seventh block or so: the four channels of a block share their lowest bit.
// Moving the colours of such a block by a level makes it keep 255. Run by "repaint.py solid", which hands over the frames
// of an imported unit in rows and takes them back.
//
//   unity command script run --file Tools/Repaint/unity/SolidAlpha.cs --entry SolidAlpha.Count --args '[["a.aseprite"]]'
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class SolidAlpha
{
    private const int Block = 4;

    public static string Fix(string[] assets, string[] sheets, string[] columns)
    {
        var text = new StringBuilder();
        for (var i = 0; i < assets.Length; i++)
            text.Append(Path.GetFileNameWithoutExtension(assets[i])).Append(": ").Append(FixOne(assets[i], sheets[i], int.Parse(columns[i]))).Append("; ");
        return text.ToString();
    }

    // Blocks of the imported textures that lie inside a figure and still let something through.
    public static string Count(string[] assets)
    {
        var text = new StringBuilder();
        foreach (var asset in assets)
        {
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(asset);
            int width = texture.width, open = 0, solid = 0;
            var pixels = Read(texture);
            for (var block = 0; block < pixels.Length / (Block * Block); block++)
            {
                var alphas = Cells(block, width).Select(p => pixels[p].a).ToArray();
                if (alphas.Min() < 250) continue; // an edge or empty
                solid++;
                if (alphas.Min() < 255) open++;
            }
            text.Append($"{Path.GetFileNameWithoutExtension(asset)} {open} of {solid}; ");
        }
        return text.ToString();
    }

    private static string FixOne(string asset, string sheet, int columns)
    {
        var frames = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        frames.LoadImage(File.ReadAllBytes(sheet));
        var packed = AssetDatabase.LoadAssetAtPath<Texture2D>(asset);
        var sprites = AssetDatabase.LoadAllAssetsAtPath(asset).OfType<Sprite>().ToArray();
        int width = packed.width, height = packed.height;
        var places = Places(frames, columns, sprites, width);
        var source = frames.GetPixels32();

        var image = new Color32[width * height];
        foreach (var (from, to) in places) image[to] = source[from];
        var inside = Enumerable.Range(0, image.Length / (Block * Block))
            .Where(b => Cells(b, width).All(p => image[p].a == 255)).ToArray();

        int first = 0, turns = 6;
        var open = inside;
        for (var turn = 0; turn <= turns && open.Length > 0; turn++)
        {
            var kept = Compressed(image, width, height);
            open = open.Where(b => Cells(b, width).Any(p => kept[p].a < 255)).ToArray();
            if (turn == 0) first = open.Length;
            if (turn == turns) break;
            // The block just as BC7 keeps it, the level its alpha lacks is given to the colours: now the bit can be 1.
            foreach (var p in open.SelectMany(b => Cells(b, width)))
            {
                byte Up(byte v) => (byte)Mathf.Min(v + 255 - kept[p].a, 255);
                image[p] = new Color32(Up(kept[p].r), Up(kept[p].g), Up(kept[p].b), 255);
            }
        }

        foreach (var (from, to) in places) source[from] = image[to];
        frames.SetPixels32(source);
        File.WriteAllBytes(sheet, frames.EncodeToPNG());
        Object.DestroyImmediate(frames);
        return $"{first} open blocks of {inside.Length}, {open.Length} left";
    }

    // Pixels of the sheet and of the packed texture that belong together: a frame is packed cut to what it shows.
    private static List<(int, int)> Places(Texture2D frames, int columns, Sprite[] sprites, int width)
    {
        var pixels = frames.GetPixels32();
        var places = new List<(int, int)>();
        int side = frames.width / columns; // every canvas is square
        foreach (var sprite in sprites)
        {
            var number = int.Parse(sprite.name.Substring(sprite.name.LastIndexOf('_') + 1));
            int start = (frames.height - (number / columns + 1) * side) * frames.width + number % columns * side;
            int left = side, right = -1, bottom = side, top = -1;
            for (var y = 0; y < side; y++)
            for (var x = 0; x < side; x++)
            {
                if (pixels[start + y * frames.width + x].a == 0) continue;
                left = Mathf.Min(left, x); right = Mathf.Max(right, x); bottom = Mathf.Min(bottom, y); top = Mathf.Max(top, y);
            }

            var rect = sprite.rect;
            if ((int)rect.width != right - left + 1 || (int)rect.height != top - bottom + 1)
                throw new System.Exception($"{sprite.name}: {rect.size} is not {right - left + 1}x{top - bottom + 1}, import the unit first");
            for (var y = bottom; y <= top; y++)
            for (var x = left; x <= right; x++)
                places.Add((start + y * frames.width + x, ((int)rect.y + y - bottom) * width + (int)rect.x + x - left));
        }

        return places;
    }

    private static IEnumerable<int> Cells(int block, int width)
    {
        int across = width / Block, start = block / across * Block * width + block % across * Block;
        for (var y = 0; y < Block; y++)
        for (var x = 0; x < Block; x++)
            yield return start + y * width + x;
    }

    private static Color32[] Compressed(Color32[] pixels, int width, int height)
    {
        var texture = new Texture2D(width, height, TextureFormat.RGBA32, false);
        texture.SetPixels32(pixels);
        texture.Apply();
        EditorUtility.CompressTexture(texture, TextureFormat.BC7, TextureCompressionQuality.Normal);
        var result = Read(texture);
        Object.DestroyImmediate(texture);
        return result;
    }

    private static Color32[] Read(Texture2D texture)
    {
        var target = RenderTexture.GetTemporary(texture.width, texture.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var active = RenderTexture.active;
        Graphics.Blit(texture, target);
        RenderTexture.active = target;
        var copy = new Texture2D(texture.width, texture.height, TextureFormat.RGBA32, false);
        copy.ReadPixels(new Rect(0, 0, texture.width, texture.height), 0, 0);
        RenderTexture.active = active;
        RenderTexture.ReleaseTemporary(target);
        var pixels = copy.GetPixels32();
        Object.DestroyImmediate(copy);
        return pixels;
    }
}
