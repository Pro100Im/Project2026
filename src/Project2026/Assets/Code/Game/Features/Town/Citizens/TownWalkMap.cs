using System;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    public struct TownRepairSpot
    {
        public Vector2 Position;
        public bool Valid;
        public bool FaceLeft;
        public bool IsHouse;
        public bool Occupied;
    }

    /// <summary>
    /// Walkable cells of the town and the places where a building can be repaired.
    /// All arrays are allocated once with the map; rebuilding and path finding do not allocate.
    /// </summary>
    public class TownWalkMap
    {
        public const float CellSize = 0.125f;
        public const int MaxPathPoints = 64;
        public const int SpotsPerBuilding = 2;

        private const int MaxSpots = 64;
        private const float DiagonalCost = 1.41421356f;
        private const float SightStep = 0.04f;

        private static readonly int[] StepX = { 1, -1, 0, 0, 1, 1, -1, -1 };
        private static readonly int[] StepY = { 0, 0, 1, -1, 1, -1, 1, -1 };

        public readonly TownRepairSpot[] Spots = new TownRepairSpot[MaxSpots];
        public int Version { get; private set; } // changes with every rebuild
        public int SpotCount { get; private set; }
        public int WalkableCount { get; private set; }
        public int OpenCount { get; private set; }

        private readonly Vector2 _origin;
        private readonly int _width;
        private readonly int _height;

        private readonly bool[] _walkable;
        private readonly bool[] _hidden; // behind something tall: fine to pass, not to stop at
        private readonly int[] _walkableCells;
        private readonly int[] _openCells; // walkable and not hidden
        private readonly int[] _region;
        private readonly int[] _queue; // flood fill queue, then the cells of a found path

        private readonly float[] _cost;
        private readonly float[] _priority;
        private readonly int[] _parent;
        private readonly int[] _heap;
        private readonly int[] _heapIndex; // -1 not visited, -2 closed, otherwise the place in the heap
        private int _heapCount;

        public TownWalkMap(Bounds bounds)
        {
            _origin = bounds.min;
            _width = Mathf.Max(1, Mathf.CeilToInt(bounds.size.x / CellSize));
            _height = Mathf.Max(1, Mathf.CeilToInt(bounds.size.y / CellSize));

            var count = _width * _height;
            _walkable = new bool[count];
            _hidden = new bool[count];
            _walkableCells = new int[count];
            _openCells = new int[count];
            _region = new int[count];
            _queue = new int[count];
            _cost = new float[count];
            _priority = new float[count];
            _parent = new int[count];
            _heap = new int[count];
            _heapIndex = new int[count];
        }

        public void Begin(TownWalkArea area, float edgeInset)
        {
            SpotCount = 0;
            Array.Clear(Spots, 0, Spots.Length);
            Array.Clear(_hidden, 0, _hidden.Length);

            for (var i = 0; i < _walkable.Length; i++)
            {
                var p = GetPosition(i);

                _walkable[i] =
                    area.IsGround(p) &&
                    area.IsGround(p + new Vector2(edgeInset, 0f)) &&
                    area.IsGround(p - new Vector2(edgeInset, 0f)) &&
                    area.IsGround(p + new Vector2(0f, edgeInset)) &&
                    area.IsGround(p - new Vector2(0f, edgeInset));
            }
        }

        public void Block(Rect rect) => Mark(_walkable, rect, false);

        public void Hide(Rect rect) => Mark(_hidden, rect, true);

        private void Mark(bool[] cells, Rect rect, bool value)
        {
            // Cells whose centers are inside the rect.
            var fromX = Mathf.Max(0, Mathf.CeilToInt(((rect.xMin - _origin.x) / CellSize) - 0.5f));
            var fromY = Mathf.Max(0, Mathf.CeilToInt(((rect.yMin - _origin.y) / CellSize) - 0.5f));
            var toX = Mathf.Min(_width - 1, Mathf.FloorToInt(((rect.xMax - _origin.x) / CellSize) - 0.5f));
            var toY = Mathf.Min(_height - 1, Mathf.FloorToInt(((rect.yMax - _origin.y) / CellSize) - 0.5f));

            for (var y = fromY; y <= toY; y++)
            for (var x = fromX; x <= toX; x++)
                cells[(y * _width) + x] = value;
        }

        /// <summary>Keeps only the largest connected region, so every walkable cell can be reached.</summary>
        public void End()
        {
            Version++;
            Array.Clear(_region, 0, _region.Length);

            var regions = 0;
            var best = 0;
            var bestSize = 0;

            for (var i = 0; i < _walkable.Length; i++)
            {
                if (!_walkable[i] || _region[i] != 0)
                    continue;

                var size = Fill(i, ++regions);

                if (size <= bestSize)
                    continue;

                best = regions;
                bestSize = size;
            }

            WalkableCount = 0;
            OpenCount = 0;

            for (var i = 0; i < _walkable.Length; i++)
            {
                _walkable[i] = _walkable[i] && _region[i] == best;

                if (!_walkable[i])
                    continue;

                _walkableCells[WalkableCount++] = i;

                if (!_hidden[i])
                    _openCells[OpenCount++] = i;
            }
        }

        public Vector2 GetWalkablePosition(int index) => GetPosition(_walkableCells[index]);

        public Vector2 GetOpenPosition(int index) => GetPosition(_openCells[index]);

        /// <summary>Adds the place even when it is not valid, so the spots of a building keep their indices.</summary>
        public void AddSpot(TownRepairSpot spot)
        {
            if (SpotCount < Spots.Length)
                Spots[SpotCount++] = spot;
        }

        public bool TryGetNearestOpen(Vector2 position, float maxDistance, out Vector2 nearest)
        {
            var cell = FindNearest(_openCells, OpenCount, position, maxDistance);
            nearest = cell >= 0 ? GetPosition(cell) : position;

            return cell >= 0;
        }

        /// <summary>May be behind something tall: only to pass by.</summary>
        public bool TryGetNearestWalkable(Vector2 position, out Vector2 nearest)
        {
            var cell = FindNearest(_walkableCells, WalkableCount, position, float.MaxValue);
            nearest = cell >= 0 ? GetPosition(cell) : position;

            return cell >= 0;
        }

        public bool TryFindPath(Vector2 from, Vector2 to, TownCitizenPath path)
        {
            path.Length = 0;
            path.Index = 0;

            var start = FindNearest(_walkableCells, WalkableCount, from, float.MaxValue);
            var goal = FindNearest(_walkableCells, WalkableCount, to, float.MaxValue);

            if (start < 0 || goal < 0 || !Search(start, goal))
                return false;

            var count = 0;
            for (var cell = goal; cell != start; cell = _parent[cell])
                _queue[count++] = cell;
            _queue[count++] = start;

            // The path is stored goal first. Walk it backwards and keep only the corners.
            var current = count - 1;

            if ((GetPosition(start) - from).sqrMagnitude > 0.0001f)
                path.Points[path.Length++] = GetPosition(start);

            while (current > 0)
            {
                var next = current - 1;

                while (next > 0 && IsVisible(GetPosition(_queue[current]), GetPosition(_queue[next - 1])))
                    next--;

                if (path.Length >= path.Points.Length)
                    return false;

                path.Points[path.Length++] = GetPosition(_queue[next]);
                current = next;
            }

            return true;
        }

        private Vector2 GetPosition(int cell) => new(
            _origin.x + ((cell % _width) + 0.5f) * CellSize,
            _origin.y + ((cell / _width) + 0.5f) * CellSize);

        private int FindNearest(int[] cells, int count, Vector2 position, float maxDistance)
        {
            var best = -1;
            var bestDistance = maxDistance >= float.MaxValue ? float.MaxValue : maxDistance * maxDistance;

            for (var i = 0; i < count; i++)
            {
                var distance = (GetPosition(cells[i]) - position).sqrMagnitude;

                if (distance >= bestDistance)
                    continue;

                best = cells[i];
                bestDistance = distance;
            }

            return best;
        }

        private bool IsVisible(Vector2 from, Vector2 to)
        {
            var steps = Mathf.CeilToInt(Vector2.Distance(from, to) / SightStep);

            for (var i = 1; i < steps; i++)
            {
                var p = (Vector2.Lerp(from, to, (float)i / steps) - _origin) / CellSize;

                if (!IsWalkable(Mathf.FloorToInt(p.x), Mathf.FloorToInt(p.y)))
                    return false;
            }

            return true;
        }

        private bool IsWalkable(int x, int y) =>
            x >= 0 && y >= 0 && x < _width && y < _height && _walkable[(y * _width) + x];

        // Diagonal steps do not cut corners.
        private bool CanStep(int x, int y, int step) =>
            IsWalkable(x + StepX[step], y + StepY[step]) &&
            (step < 4 || (IsWalkable(x + StepX[step], y) && IsWalkable(x, y + StepY[step])));

        private int Fill(int start, int region)
        {
            var head = 0;
            var tail = 0;

            _region[start] = region;
            _queue[tail++] = start;

            while (head < tail)
            {
                var cell = _queue[head++];
                var x = cell % _width;
                var y = cell / _width;

                for (var s = 0; s < StepX.Length; s++)
                {
                    if (!CanStep(x, y, s))
                        continue;

                    var next = ((y + StepY[s]) * _width) + x + StepX[s];

                    if (_region[next] != 0)
                        continue;

                    _region[next] = region;
                    _queue[tail++] = next;
                }
            }

            return tail;
        }

        // A* over 8 neighbours.
        private bool Search(int start, int goal)
        {
            Array.Fill(_heapIndex, -1);
            _heapCount = 0;

            _cost[start] = 0f;
            _parent[start] = start;
            Push(start, 0f);

            while (_heapCount > 0)
            {
                var cell = Pop();

                if (cell == goal)
                    return true;

                var x = cell % _width;
                var y = cell / _width;

                for (var s = 0; s < StepX.Length; s++)
                {
                    if (!CanStep(x, y, s))
                        continue;

                    var next = ((y + StepY[s]) * _width) + x + StepX[s];
                    var state = _heapIndex[next];

                    if (state == -2)
                        continue;

                    var cost = _cost[cell] + (s < 4 ? 1f : DiagonalCost);

                    if (state >= 0 && cost >= _cost[next])
                        continue;

                    _cost[next] = cost;
                    _parent[next] = cell;
                    Push(next, cost + Estimate(next, goal));
                }
            }

            return false;
        }

        private float Estimate(int from, int to)
        {
            var dx = Mathf.Abs((from % _width) - (to % _width));
            var dy = Mathf.Abs((from / _width) - (to / _width));

            return Mathf.Max(dx, dy) + ((DiagonalCost - 1f) * Mathf.Min(dx, dy));
        }

        // Adds the cell, or moves it up when it is already in the heap with a higher priority value.
        private void Push(int cell, float priority)
        {
            _priority[cell] = priority;

            var i = _heapIndex[cell] >= 0 ? _heapIndex[cell] : _heapCount++;

            while (i > 0)
            {
                var up = (i - 1) / 2;

                if (_priority[_heap[up]] <= priority)
                    break;

                Place(_heap[up], i);
                i = up;
            }

            Place(cell, i);
        }

        private int Pop()
        {
            var top = _heap[0];
            var last = _heap[--_heapCount];
            _heapIndex[top] = -2;

            if (_heapCount == 0)
                return top;

            var i = 0;

            while (true)
            {
                var child = (i * 2) + 1;

                if (child >= _heapCount)
                    break;

                if (child + 1 < _heapCount && _priority[_heap[child + 1]] < _priority[_heap[child]])
                    child++;

                if (_priority[_heap[child]] >= _priority[last])
                    break;

                Place(_heap[child], i);
                i = child;
            }

            Place(last, i);
            return top;
        }

        private void Place(int cell, int index)
        {
            _heap[index] = cell;
            _heapIndex[cell] = index;
        }
    }
}
