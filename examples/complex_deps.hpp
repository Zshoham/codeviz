#pragma once
#include <algorithm>
#include <string>

class GameCharacter {
public:
  GameCharacter(std::string name, int lvl, int str, int agi, int intel,
                double weapon_dmg, double armor_val)
      : name(std::move(name)), level(lvl), base_strength(str),
        base_agility(agi), base_intellect(intel),
        strength(base_strength + level * 2), agility(base_agility + level * 1),
        intellect(base_intellect + level * 3),
        stamina(strength / 2 + agility / 3),
        max_health(100 + stamina * 10 + level * 15), current_health(max_health),
        max_mana(50 + intellect * 8 + level * 5), current_mana(max_mana),
        health_regen(max_health * 0.01 + stamina * 0.5),
        mana_regen(max_mana * 0.02 + intellect * 0.3),
        base_weapon_damage(weapon_dmg),
        physical_power(strength * 1.5 + agility * 0.5),
        attack_damage(base_weapon_damage + physical_power),
        spell_power(intellect * 2.0 + level * 1.5),
        crit_chance(std::min(agility * 0.4 + intellect * 0.1, 75.0)),
        crit_multiplier(1.5 + crit_chance * 0.005),
        effective_physical_dps(
            attack_damage *
            (1.0 + crit_chance / 100.0 * (crit_multiplier - 1.0))),
        effective_spell_dps(spell_power * (1.0 + crit_chance / 200.0 *
                                                     (crit_multiplier - 1.0))),
        base_armor(armor_val),
        armor_rating(base_armor + agility * 2.0 + strength * 0.5),
        damage_reduction(armor_rating / (armor_rating + 400.0 + level * 20.0)),
        effective_health(max_health / (1.0 - damage_reduction)),
        dodge_chance(std::min(agility * 0.3 + level * 0.1, 50.0)),
        block_chance(std::min(strength * 0.2 + base_armor * 0.05, 40.0)),
        avoidance(1.0 -
                  (1.0 - dodge_chance / 100.0) * (1.0 - block_chance / 100.0)),
        survivability_score(effective_health * (1.0 + avoidance) +
                            health_regen * 100.0),
        power_score(effective_physical_dps + effective_spell_dps +
                    spell_power * 0.2),
        gear_score(power_score + survivability_score + max_mana * 0.1 +
                   mana_regen * 5.0) {}

private:
  std::string name;
  int level;

  int base_strength;
  int base_agility;
  int base_intellect;

  int strength;
  int agility;
  int intellect;
  int stamina;

  double max_health;
  double current_health;
  double max_mana;
  double current_mana;
  double health_regen;
  double mana_regen;

  double base_weapon_damage;
  double physical_power;
  double attack_damage;
  double spell_power;
  double crit_chance;
  double crit_multiplier;
  double effective_physical_dps;
  double effective_spell_dps;

  double base_armor;
  double armor_rating;
  double damage_reduction;
  double effective_health;
  double dodge_chance;
  double block_chance;
  double avoidance;

  double survivability_score;
  double power_score;
  double gear_score;
};
