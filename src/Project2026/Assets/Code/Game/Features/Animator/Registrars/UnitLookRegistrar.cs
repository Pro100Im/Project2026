using Code.Game.Common.Look;
using Code.Infrastructure.View.Registrars;

namespace Code.Game.Features.Animator.Registrars
{
    /// <summary>On units that are drawn from the front and from behind too. Without it a unit shows only its side.</summary>
    public class UnitLookRegistrar : EntityComponentRegistrar
    {
        public override void RegisterComponents()
        {
            if (!Entity.hasUnitLook)
                Entity.AddUnitLook(LookDirection.Side);
        }

        public override void UnregisterComponents()
        {
            if (Entity.hasUnitLook)
                Entity.RemoveUnitLook();
        }
    }
}
