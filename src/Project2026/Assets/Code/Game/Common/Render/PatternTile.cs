using UnityEngine;
using UnityEngine.Tilemaps;

namespace Code.Game.Common.Render
{
    /// Tile cut into a grid of sprites that together make one seamless picture: the cell position picks the piece.
    /// Keeps painted grass and water from looking the same in every cell. Filled by Tools/Repaint/terrain.py.
    [CreateAssetMenu(menuName = "2D/Tiles/Pattern Tile")]
    public class PatternTile : Tile
    {
        [Tooltip("Pieces of the picture, row by row from the top left one.")]
        public Sprite[] m_Pattern;
        [Min(1)] public int m_Columns = 1;

        public override void GetTileData(Vector3Int position, ITilemap tilemap, ref TileData tileData)
        {
            base.GetTileData(position, tilemap, ref tileData);
            if (m_Pattern == null || m_Pattern.Length < m_Columns)
                return;

            int rows = m_Pattern.Length / m_Columns;
            tileData.sprite = m_Pattern[Wrap(-position.y, rows) * m_Columns + Wrap(position.x, m_Columns)];
        }

        static int Wrap(int value, int count) => (value % count + count) % count;
    }
}
