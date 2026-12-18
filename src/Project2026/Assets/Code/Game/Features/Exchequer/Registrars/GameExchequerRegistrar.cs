using Code.Infrastructure.View.Registrars;
using UnityEngine;

namespace Code.Game.Features.Exchequer.Registrars
{
    public class GameExchequerRegistrar : MetaEntityComponentRegistrar
    {
        [SerializeField] private GameExchequerView _gameExchequerView;

        [Header("Start of battle")]
        [SerializeField, Min(0)] private int _startMeal = 100;
        [SerializeField, Min(0)] private int _startMana = 100;
        [SerializeField, Min(0)] private int _startGold = 100;

        public override void RegisterComponents()
        {
            Entity.AddGameExchequer(_gameExchequerView);
            Entity.AddExchequerMealCapacity(_startMeal);
            Entity.AddExchequerManaCapacity(_startMana);
            Entity.AddExchequerGoldCapacity(_startGold);

            _gameExchequerView.SetStart(_startMeal, _startMana, _startGold);
        }

        public override void UnregisterComponents()
        {
            if (Entity.hasGameExchequer)
                Entity.RemoveGameExchequer();
            if (Entity.hasExchequerMealCapacity)
                Entity.RemoveExchequerMealCapacity();
            if (Entity.hasExchequerManaCapacity)
                Entity.RemoveExchequerManaCapacity();
            if (Entity.hasExchequerGoldCapacity)
                Entity.RemoveExchequerGoldCapacity();
        }
    }
}
