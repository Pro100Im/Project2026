using Assets.Code.Game.StaticData.Property;
using Code.Game.StaticData.Configs;
using Code.Game.StaticData.Data;
using Code.Game.StaticData.Property;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Code.Game.Features.Bestiary
{
    // What the bestiary says about an enemy, read from its battle config.
    public static class BestiaryText
    {
        private const string None = "0";

        public static string Health(EntityConfig config) => Number(config.GetProperty<HealthProperty>()?.Health ?? 0);

        public static string Speed(EntityConfig config) => Number(config.GetProperty<SpeedProperty>()?.Speed ?? 0f);

        public static string Damage(EntityConfig config)
        {
            var text = Append(null, config.GetProperty<PhysicalAttackProperty>()?.PhysicalDamage ?? 0, "PHYSICAL");
            text = Append(text, config.GetProperty<FireAttackProperty>()?.Damage ?? 0, "FIRE");
            text = Append(text, config.GetProperty<FrostAttackProperty>()?.Damage ?? 0, "FROST");
            text = Append(text, config.GetProperty<LightningAttackProperty>()?.Damage ?? 0, "LIGHTNING");
            text = Append(text, config.GetProperty<ChaosAttackProperty>()?.Damage ?? 0, "CHAOS");
            text = Append(text, config.GetProperty<LightAttackProperty>()?.Damage ?? 0, "LIGHT");
            return text ?? None;
        }

        public static string Range(EntityConfig config)
        {
            var attack = config.GetProperty<AttackProperty>();
            return attack == null ? None : attack.IsMelee ? "MELEE" : Number(attack.Range);
        }

        public static string AttackCooldown(EntityConfig config)
        {
            var attack = config.GetProperty<AttackProperty>();
            return attack == null ? None : Number(attack.Cooldown) + " SEC";
        }

        public static string Reward(EntityConfig config)
        {
            var reward = config.GetProperty<RewardProperty>()?.Reward;

            if (reward == null)
                return None;

            var text = Append(null, reward.GetProperty<ExchequerGoldChangeProperty>()?.Value ?? 0, "GOLD");
            text = Append(text, reward.GetProperty<ExchequerMealChangeProperty>()?.Value ?? 0, "MEAL");
            text = Append(text, reward.GetProperty<ExchequerManaChangeProperty>()?.Value ?? 0, "MANA");
            return text ?? None;
        }

        // Physical, fire, frost, lightning, chaos, light: the order of the titles in TownBestiaryDetails.
        public static void Defense(EntityConfig config, string[] values)
        {
            values[0] = Number(config.GetProperty<PhysicalResistanceProperty>()?.Resistance ?? 0);
            values[1] = Number(config.GetProperty<FireResistanceProperty>()?.Resistance ?? 0);
            values[2] = Number(config.GetProperty<FrostResistanceProperty>()?.Resistance ?? 0);
            values[3] = Number(config.GetProperty<LightningResistanceProperty>()?.Resistance ?? 0);
            values[4] = Number(config.GetProperty<ChaosResistanceProperty>()?.Resistance ?? 0);
            values[5] = Number(config.GetProperty<LightResistanceProperty>()?.Resistance ?? 0);
        }

        // A new enemy mechanic gets its line here.
        public static void Traits(EntityConfig config, List<BestiaryTrait> traits)
        {
            traits.Clear();

            var attack = config.GetProperty<AttackProperty>();
            var projectile = config.GetProperty<ProjectileProperty>()?.Projectile;
            var block = config.GetProperty<PassiveBlockProperty>();

            if (attack == null)
                traits.Add(new BestiaryTrait("PEACEFUL", "Never attacks."));

            if (block != null && block.Chance > 0f)
                traits.Add(new BestiaryTrait("BLOCK", $"{Mathf.RoundToInt(block.Chance * 100f)}% chance to fully block a direct hit. Area damage gets through."));

            if (attack != null && !attack.IsMelee)
                traits.Add(new BestiaryTrait("RANGED", $"Attacks from a distance of up to {Number(attack.Range)}."));

            var blast = projectile == null ? null : projectile.GetProperty<AreaAttackProperty>();

            if (blast != null && blast.Area > 0f)
                traits.Add(new BestiaryTrait("BLAST", $"Its shots hit everyone within {Number(blast.Area)} of the target."));

            // A debuff sits on whatever deals the hit: the unit itself or its projectile.
            if (Has<CombustionEffectProperty>(config, projectile))
                traits.Add(new BestiaryTrait("BURN", "Its hits set the target on fire."));

            if (Has<ChillEffectProperty>(config, projectile))
                traits.Add(new BestiaryTrait("CHILL", "Its hits slow the target down."));

            if (Has<FreezeEffectProperty>(config, projectile))
                traits.Add(new BestiaryTrait("FREEZE", "Its hits freeze the target."));

            if (Has<BlindEffectProperty>(config, projectile))
                traits.Add(new BestiaryTrait("BLIND", "Its hits blind the target: it cannot attack for a while."));
        }

        private static bool Has<T>(EntityConfig config, EntityConfig projectile) where T : Code.Game.StaticData.EntityProperty =>
            config.GetProperty<T>() != null || (projectile != null && projectile.GetProperty<T>() != null);

        private static string Append(string text, int amount, string unit)
        {
            if (amount <= 0)
                return text;

            var part = $"{amount} {unit}";
            return text == null ? part : $"{text} {part}";
        }

        private static string Number(float value) => value.ToString("0.##", CultureInfo.InvariantCulture);
    }

    public readonly struct BestiaryTrait
    {
        public BestiaryTrait(string title, string description)
        {
            Title = title;
            Description = description;
        }

        public string Title { get; }
        public string Description { get; }
    }
}
