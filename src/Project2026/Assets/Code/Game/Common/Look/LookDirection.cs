namespace Code.Game.Common.Look
{
    /// <summary>What the camera sees of a figure. Arrays of pictures and animator states go in this order.</summary>
    public enum LookDirection
    {
        Side, // drawn looking right, mirrored for left
        Down, // the face: it walks down the screen
        Up    // the back
    }
}
