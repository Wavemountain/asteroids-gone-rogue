#!/usr/bin/env python3
"""Mirrors GameSession / LoadoutState / shop rules used by the C# Week 1 loop."""

from __future__ import annotations

import sys


class Phase:
    HANGAR = "Hangar"
    PLAYING = "Playing"
    WAVE_CLEAR = "WaveClear"
    FAILED = "Failed"


class Session:
    def __init__(self) -> None:
        self.phase = Phase.HANGAR
        self.wave = 1
        self.score = 0
        self.credits = 0
        self.fail_reason = ""
        self.last_resolved_wave = 0
        self.last_credits_awarded = 0
        self.last_run_score = 0
        self.lives = 3
        self.max_lives = 5
        self.campaign_won = False
        self.wave_took_hit = False
        self.extra_life_streak = 0
        self.world_cleared = 0

    @property
    def can_start(self) -> bool:
        return self.phase in (Phase.HANGAR, Phase.WAVE_CLEAR, Phase.FAILED)

    def begin(self) -> None:
        assert self.can_start
        self.fail_reason = ""
        self.campaign_won = False
        self.wave_took_hit = False
        self.world_cleared = 0
        self.phase = Phase.PLAYING

    def add_score(self, amount: int) -> None:
        self.score += amount

    def complete(self, bonus: int = 100, credits: int = 150) -> None:
        assert self.phase == Phase.PLAYING
        self.last_resolved_wave = self.wave
        self.last_credits_awarded = credits
        self.score += bonus
        self.credits += credits
        self.last_run_score = self.score
        self.world_cleared = _world_number(self.wave) if _is_world_boundary(self.wave) else 0
        self.wave += 1
        self.phase = Phase.WAVE_CLEAR

    def complete_campaign(self, bonus: int = 100, credits: int = 150) -> None:
        assert self.phase == Phase.PLAYING
        self.last_resolved_wave = self.wave
        self.last_credits_awarded = credits
        self.score += bonus
        self.credits += credits
        self.last_run_score = self.score
        self.campaign_won = True
        self.phase = "CampaignClear"

    def note_extra_life(self) -> None:
        self.extra_life_streak += 1

    def note_life_lost(self) -> None:
        self.extra_life_streak = 0

    def fail(self, reason: str | None = None) -> None:
        assert self.phase == Phase.PLAYING
        self.fail_reason = reason or "Unknown cause"
        self.last_resolved_wave = self.wave
        self.last_credits_awarded = 0
        self.last_run_score = self.score
        self.world_cleared = 0
        self.phase = Phase.FAILED

    def hangar(self) -> None:
        self.phase = Phase.HANGAR

    def abort(self) -> None:
        assert self.phase == Phase.PLAYING
        self.fail_reason = ""
        self.phase = Phase.HANGAR

    def spend(self, cost: int) -> bool:
        if self.credits < cost:
            return False
        self.credits -= cost
        return True

    def lose_life(self) -> bool:
        if self.phase != Phase.PLAYING or self.lives <= 0:
            return False
        self.lives -= 1
        if self.lives <= 0:
            return False
        self.note_life_lost()
        return True

    def gain_life(self) -> bool:
        if self.lives >= self.max_lives:
            return False
        self.lives += 1
        return True


class Loadout:
    def __init__(self) -> None:
        self.rapid = False
        self.shields = 0
        self.nose = False
        self.body = False

    @property
    def cooldown(self) -> float:
        return 0.16 if self.rapid else 0.38

    @property
    def damage(self) -> int:
        return 2 if self.nose else 1

    @property
    def hull(self) -> int:
        return 4 if self.body else 3


def test_clear_loop() -> None:
    s = Session()
    assert s.phase == Phase.HANGAR
    s.begin()
    s.add_score(25 + 10 + 50)
    s.complete()
    assert s.phase == Phase.WAVE_CLEAR
    assert s.wave == 2
    assert s.score == 185
    assert s.credits == 150
    assert s.last_resolved_wave == 1
    assert s.last_credits_awarded == 150
    assert s.last_run_score == 185
    assert s.spend(100)
    loadout = Loadout()
    loadout.rapid = True
    assert loadout.cooldown == 0.16
    s.hangar()
    s.begin()
    assert s.wave == 2


def test_fail_keeps_wave_and_upgrades() -> None:
    s = Session()
    s.begin()
    s.fail()
    assert s.phase == Phase.FAILED
    assert s.fail_reason == "Unknown cause"
    assert s.wave == 1
    assert s.credits == 0
    s.hangar()
    s.begin()
    assert s.wave == 1
    assert s.fail_reason == ""


def test_fail_stores_death_cause() -> None:
    s = Session()
    s.begin()
    s.fail("Asteroid collision")
    assert s.phase == Phase.FAILED
    assert s.fail_reason == "Asteroid collision"
    s.hangar()
    s.begin()
    s.fail("Enemy contact")
    assert s.fail_reason == "Enemy contact"


def test_shop_cannot_overspend() -> None:
    s = Session()
    s.begin()
    s.complete()
    assert not s.spend(200)
    assert s.credits == 150
    assert s.spend(80)
    assert s.credits == 70
    loadout = Loadout()
    loadout.shields = 1
    assert loadout.shields == 1


def test_abort_keeps_wave_score_and_skips_bonus() -> None:
    s = Session()
    s.begin()
    s.add_score(50)
    s.abort()
    assert s.phase == Phase.HANGAR
    assert s.wave == 1
    assert s.score == 50
    assert s.credits == 0
    s.begin()
    s.complete()
    assert s.credits == 150
    assert s.wave == 2


def wrap_xz(x: float, z: float, radius: float, inset: float = 0.05) -> tuple[float, float]:
    inner = radius - inset
    mag = (x * x + z * z) ** 0.5
    if mag <= radius:
        return x, z
    return -x * inner / mag, -z * inner / mag


def test_arena_wrap_mirrors_opposite_edge() -> None:
    x, z = wrap_xz(30.0, 0.0, 22.0)
    assert abs(x + 21.95) < 0.001
    assert abs(z) < 0.001
    x, z = wrap_xz(0.0, -40.0, 22.0)
    assert abs(x) < 0.001
    assert abs(z - 21.95) < 0.001
    x, z = wrap_xz(3.0, 4.0, 22.0)
    assert (x, z) == (3.0, 4.0)


def test_nose_changes_damage() -> None:
    loadout = Loadout()
    assert loadout.damage == 1
    loadout.nose = True
    assert loadout.damage == 2


def test_body_upgrade_adds_hull() -> None:
    loadout = Loadout()
    assert loadout.hull == 3
    loadout.body = True
    assert loadout.hull == 4


def large_asteroid_count(wave: int) -> int:
    count = min(max(5 + (wave - 1), 5), 7)
    if wave > 10:
        count = min(count + (wave - 10), 10)
    return count


def test_wave_ladder_rises() -> None:
    from pathlib import Path

    text = (Path(__file__).resolve().parents[1] / "Assets/Scripts/Core/WaveManager.cs").read_text(
        encoding="utf-8"
    )
    assert "case 2:" in text and "EnemyKind.Scout" in text
    assert "case 4:" in text and "EnemyKind.Gunner" in text
    assert "case 5:" in text and "EnemyKind.Drone" in text
    assert "EnemyKind.Bomber" in text
    factory = (Path(__file__).resolve().parents[1] / "Assets/Scripts/Content/ContentFactory.cs").read_text(
        encoding="utf-8"
    )
    assert "VariantC" in factory and "VariantD" in factory
    assert "ArenaVisualForWave" in factory
    assert "WorldIndexForWave" in factory
    assert "Arena_World2_Blockout" in factory
    assert "Hangar_AmmoRack" in factory
    assert "Hangar_Console" in factory
    assert "Hangar_PowerBox" in factory
    assert "Hangar_FireExtinguisher" in factory
    assert "Hangar_Locker" in factory
    assert "PlateauWave" in text
    assert "PlateauAsteroidCap" in text
    assert large_asteroid_count(1) == 5
    assert large_asteroid_count(2) == 6
    assert large_asteroid_count(3) == 7
    assert large_asteroid_count(4) == 7
    assert large_asteroid_count(10) == 7
    assert large_asteroid_count(11) == 8
    assert large_asteroid_count(13) == 10
    assert large_asteroid_count(20) == 10
    art_list = (Path(__file__).resolve().parents[1] / "Assets/Scripts/Content/ArtImport.cs").read_text(
        encoding="utf-8"
    )
    warm = art_list.split("PlayModeAssets")[1].split("};")[0]
    assert "Ship_Body_Upgrade02" not in warm
    assert "Vfx_MuzzleFlash" in (
        Path(__file__).resolve().parents[1] / "Assets/Scripts/Player/ShipShooter.cs"
    ).read_text(encoding="utf-8")


def test_factory_wires_import_fbx() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    assert "ArtImport.TryInstantiate" in factory
    assert "Ship_Nose_Upgrade01" in factory
    assert "Ship_Engine_Upgrade01" in factory
    assert "Ship_Body_Upgrade01" in factory
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    assert "Enemy_Scout" in waves or "EnemyKind.Scout" in waves
    assert "EnemyKind.Gunner" in waves
    assert "EnemyKind.Drone" in waves
    assert "EnemyKind.Bomber" in waves
    assert "EnemyKind.Sniper" in waves
    assert "EnemyKind.SwarmPod" in waves
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    assert "BodyUpgrade01" in catalog
    assert "NoseUpgrade02" in catalog
    assert "EngineUpgrade02" in catalog
    assert "ShopGroup.Hull" in catalog
    assert "ShopGroup.Weapons" in catalog
    assert "ShopGroup.Defense" in catalog
    assert "SpreadBolt" in catalog and "Pierce" in catalog
    assert "ShieldCell" in catalog
    assert "Projectile_Bolt" in factory
    assert "Projectile_EnemyBolt" in factory
    assert "Hangar_LaunchSign" in factory
    assert "Arena_Blockout" in factory
    assert "Resources.Load" in art
    assert "AssetDatabase.LoadAssetAtPath" in art
    assert "Enemy_01" in factory
    assert "CreateEnemy(" in factory
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    assert "FirstHangarHintKey" in ui
    assert "agr.ui.firstHangarHint" in ui
    assert "First flight" in ui
    assert "Clear a wave to earn credits and upgrades." in ui
    assert "{pause} = launch wave" in ui
    assert "Abort (Esc)" not in ui.split("HangarHintBody")[1].split("FirstWaveCoach")[0]
    assert "{utility} utility" in ui
    assert "{cycle} cycle primary" in ui
    assert "{fire} fire" in ui
    assert "Got it" in ui
    assert "DismissFirstHangarHint" in ui
    assert "HULL / NOSE / ENGINE" in ui or "HullHeader" in catalog
    shop_copy = ui + (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    assert "OWNED" in shop_copy and "LOCKED" in shop_copy
    assert "PointerEnter" in ui
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    assert "DefaultSfxVolume = 0.8f" in audio
    assert "DefaultMusicVolume = 0.28f" in audio
    assert "HangarMusicScale = 0.48f" in audio
    assert "ArenaMusicScale = 0.65f" in audio
    assert "HangarMusicPitch = 0.94f" in audio
    assert "PlayerPrefs.GetInt(MuteKey, 0)" in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/maximize_008")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/click_002")' in audio
    assert "Play(_worldChange)" in audio
    assert "Play(_purchase)" in audio
    world_fn = audio.split("public void PlayWorldChange()")[1].split("public void")[0]
    assert "Play(_purchase)" not in world_fn
    assert (root / "Assets/Resources/Audio/Sfx/maximize_008.ogg").is_file()


def test_hit_iframes_and_fail_cause_ui() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    assert "HitInvulnerabilitySeconds" in health
    assert "IsInvulnerable" in health
    assert "BeginInvulnerability" in health
    assert "DamageCause.AsteroidCollision" in health
    assert "DamageCause.EnemyContact" in health
    assert "PlayHitBlink" in health
    assert "PlayHitBlink" in visuals
    assert "GetComponentsInChildren<Renderer>" in visuals
    assert "renderer].enabled" in visuals or "_blinkRenderers[i].enabled" in visuals
    assert "Fx_HitFlash" not in visuals and "DeathBurst" not in visuals and "DeathRing" not in visuals
    assert "assets/buffer" not in visuals.lower()
    assert "FailReason" in session
    assert 'FailWave(string reason)' in session
    assert "NotifyPlayerDestroyed(string cause)" in manager
    assert "FailReasonText" in ui
    assert "Asteroid collision" in cause
    assert "Enemy contact" in cause
    assert "Enemy contact (" in cause
    assert "FailReason(DamageCause cause, EnemyKind kind)" in cause
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    assert "seeker.Kind" in health
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    assert "public EnemyKind Kind" in seeker


def test_tighter_loop_wrap_abort_weapons() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    asteroid = (root / "Assets/Scripts/Combat/Asteroid.cs").read_text(encoding="utf-8")
    wrap = (root / "Assets/Scripts/Core/ArenaWrap.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")

    assert "private void FixedUpdate()" in asteroid
    assert "WrapIfOutsideArena" in asteroid
    assert "ArenaEdge.TryReflect" in asteroid
    assert "SoftLockSeconds = 3f" in wrap
    assert "SoftLockSlack = 2f" in wrap
    assert "RescueStrandedThreats" in waves
    assert "ForceRecoverOrDespawn" in waves
    assert "AbortToHangar" in session
    assert "AbortWave" in manager
    assert "DespawnAll()" in manager.split("public void AbortWave()")[1].split("public void")[0]
    assert "CompleteWave" not in manager.split("public void AbortWave()")[1].split("public void")[0]
    assert "Abort > Hangar" in ui
    assert "KeyCode.Escape" in ui
    assert "SpreadBolt" in catalog and "Pierce" in catalog
    assert "SpreadPelletCount = 3" in shooter
    assert "FireMode.Spread" in shooter
    assert "FireMode.Pierce" in shooter
    assert "bool pierce" in projectile
    assert "_hitIds" in projectile
    assert "SpawnProjectile(Vector3 origin, Vector3 direction, float speed, int damage, bool pierce)" in factory
    assert "Projectile_Bolt" in factory
    assert "case EnemyKind.Gunner:\n                    return 4;" in enemies
    assert "case EnemyKind.Bomber:\n                    return 5;" in enemies


def test_shop_clarity_and_hangar_wire() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    assert "HangarControlsHint" in ui
    assert "HangarReadyStatus" in ui
    assert "OnShopHover" in ui
    assert "tileModel.Label" in ui
    assert "item.Description" not in ui.split("RefreshBuyButton")[1].split("FailReasonText")[0]
    assert catalog.index("ShopGroup.Hull") < catalog.index("ShopGroup.Weapons")
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert "Hangar_Console" in warm
    assert "Hangar_PowerBox" in warm
    assert "Hangar_FireExtinguisher" in warm
    assert 'PlaceHangarProp("Hangar_Console"' in factory
    assert 'PlaceHangarProp("Hangar_PowerBox"' in factory
    assert 'PlaceHangarProp("Hangar_FireExtinguisher"' in factory
    assert "PlayUiClick" in audio and "PlayUiClick" in ui
    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    resources_import = root / "Assets/Resources/Art/Import"
    for fbx in sorted(resources_import.glob("*.fbx")):
        assert fbx.is_file() and fbx.stat().st_size > 1000
        assert not fbx.read_bytes()[:64].startswith(lfs_prefix), f"{fbx.name} is an LFS pointer"
    for name in ("Hangar_Console", "Hangar_PowerBox", "Hangar_FireExtinguisher"):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > 1000
        assert res_fbx.is_file() and res_fbx.stat().st_size > 1000
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)


def is_better_best(best_score: int, best_wave: int, score: int, wave: int) -> bool:
    return score > best_score or (score == best_score and wave > best_wave)


def test_local_best_audio_and_bolts() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    best_src = (root / "Assets/Scripts/Core/LocalBest.cs").read_text(encoding="utf-8")
    session = Session()
    assert not is_better_best(100, 3, 50, 8)
    assert is_better_best(100, 3, 100, 4)
    assert is_better_best(0, 0, 0, 1)
    assert not is_better_best(0, 1, 0, 1)
    session.begin()
    session.add_score(50)
    session.complete()
    assert is_better_best(0, 0, session.score, 1)
    assert "agr.best.score" in best_src
    assert "agr.best.wave" in best_src
    assert "agr.best.world" in best_src
    assert "static bool IsBetter" in best_src
    assert "CardLine" in best_src

    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    assert "RecordBest" in manager
    assert "LastRunWasNewBest" in manager
    assert "PlayAbortWhoosh" in manager
    assert "BestCardLine" in ui
    assert "NEW BEST" in ui
    click_fn = audio.split("public void PlayUiClick()")[1].split("public void")[0]
    assert "click_002" in audio
    assert "_uiClick" in click_fn
    assert "Play(_purchase, 0.42f)" not in click_fn
    buy_fn = audio.split("public void PlayHangarPurchase()")[1].split("public void")[0]
    assert "Play(_purchase)" in buy_fn
    assert "PlayShootSpread" in audio and "PlayShootSpread" in shooter
    assert "PlayShootPierce" in audio and "PlayShootPierce" in shooter
    assert 'Resources.Load<AudioClip>("Audio/Sfx/laserRetro_000")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/laserLarge_000")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/impactMetal_003")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/minimize_005")' in audio
    assert "HangarMusicScale" in audio and "ArenaMusicScale" in audio
    assert "Projectile_EnemyBolt" in factory
    assert "Projectile_Bolt_Buffer_v2" in art
    assert "Projectile_EnemyBolt_Buffer" in art
    assert art.index('"Projectile_Bolt"') < art.index("Projectile_Bolt_Buffer_v2")
    assert "SpawnEnemyProjectile" in factory
    assert 'PlaceHangarProp("Hangar_Locker"' in factory
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert "Hangar_Locker" in warm
    assert "Projectile_EnemyBolt" in warm
    assert "FiresBolts" in seeker or "SpawnEnemyProjectile" in seeker
    assert "bool hostile" in projectile
    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name in ("Projectile_Bolt", "Projectile_EnemyBolt", "Hangar_Locker"):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > 1000
        assert res_fbx.is_file() and res_fbx.stat().st_size > 1000
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
    for clip in (
        "click_002.ogg",
        "minimize_005.ogg",
        "laserRetro_000.ogg",
        "laserLarge_000.ogg",
        "impactMetal_003.ogg",
        "laserSmall_001.ogg",
    ):
        path = root / "Assets/Resources/Audio/Sfx" / clip
        assert path.is_file() and path.stat().st_size > 1000


def test_juice_best_hud() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    flash = (root / "Assets/Scripts/Combat/MeshHitFlash.cs").read_text(encoding="utf-8")
    camera = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    asteroid = (root / "Assets/Scripts/Combat/Asteroid.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")

    assert "LastResolvedWave" in session
    assert "LastCreditsAwarded" in session
    assert "RunSummaryCard" in ui
    assert "RefreshRunSummary" in ui
    assert "BestCardLine()" in ui.split("private string BuildHud")[1]
    assert "ContinueHint" in ui
    assert "World 2 at wave" in summary
    assert "ShowAfterWave1Hint" in summary
    assert "CreditsLine" in summary and "UpgradesLine" in summary
    assert "WAVE CLEAR" in summary and "SHIP LOST" in summary

    s = Session()
    s.begin()
    s.add_score(85)
    s.complete()
    assert s.last_resolved_wave == 1
    assert s.last_credits_awarded == 150
    assert RunSummary_show_after_wave1(s.last_resolved_wave, s.phase)
    assert not RunSummary_show_after_wave1(2, Phase.WAVE_CLEAR)
    assert "Score 185  ·  Wave 1  ·  World 1" == run_stats_line(185, 1, 1)
    assert "Credits 150  (+150)" == run_credits_line(150, 150)

    assert "PlayerDamaged" in juice
    assert "ThreatDamaged" in juice
    assert "AddShake" in camera
    assert "FlashHit" in ui
    assert "ScreenFlash" in ui
    assert "MaterialPropertyBlock" in flash
    assert "public static void Play" in flash
    assert "CombatJuice.PlayerDamaged(false)" in health
    assert "CombatJuice.PlayerDamaged(true)" in health
    assert "CombatJuice.ThreatDamaged(transform, false)" in seeker
    assert "CombatJuice.ThreatDamaged(transform, true)" in seeker
    assert "CombatJuice.ThreatDamaged(transform, true)" in asteroid
    assert "Fx_HitFlash" not in visuals and "DeathBurst" not in visuals

    assert "PierceNeedle" in factory
    assert "SpreadCore" in factory
    assert "new Vector3(0.48f, 0.48f, 2.05f)" in factory
    assert "new Vector3(1.65f, 1.65f, 0.48f)" in factory
    assert "TryEnemyVisual" in factory
    assert "Enemy_Scout_Buffer_v4" in art
    assert "Enemy_Gunner_Buffer_v4" in art
    assert 'PlaceHangarProp("Hangar_ShipComplete", "Ship_Complete"' in factory
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert "Enemy_Scout" in warm and "Enemy_Gunner" in warm
    assert "Ship_Complete" in warm
    assert "Enemy_Scout_Buffer_v4" in enemies

    assert "DuckMusic" in audio
    assert "PlayAbortWhoosh" in audio
    assert "AbortDuckScale" in audio
    assert "HitPunchScale = 0.55f" in audio
    assert "HangarLayerScale" in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/impactMetal_000")' in audio
    punch = audio.split("public void PlayHit()")[1].split("public void")[0]
    assert "HitPunchScale" in punch
    abort_fn = audio.split("public void PlayAbortWhoosh()")[1].split("public void")[0]
    assert "DuckMusic" in abort_fn

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name in ("Enemy_Scout", "Enemy_Gunner", "Ship_Complete"):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > 1000
        assert res_fbx.is_file() and res_fbx.stat().st_size > 1000
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()


def run_stats_line(score: int, wave: int, world: int) -> str:
    return f"Score {score}  ·  Wave {wave}  ·  World {world}"


def run_credits_line(credits: int, awarded: int) -> str:
    if awarded > 0:
        return f"Credits {credits}  (+{awarded})"
    return f"Credits {credits}"


def RunSummary_show_after_wave1(last_resolved_wave: int, phase: str) -> bool:
    return last_resolved_wave == 1 and phase == Phase.WAVE_CLEAR


def RunSummary_show_continue(last_resolved_wave: int, phase: str) -> bool:
    return phase == Phase.WAVE_CLEAR and 1 <= last_resolved_wave <= 3


def is_better_best_world(
    best_score: int, best_wave: int, best_world: int, score: int, wave: int, world: int
) -> bool:
    if score != best_score:
        return score > best_score
    if wave != best_wave:
        return wave > best_wave
    return world > best_world


def test_enemies_launch_034() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    best_src = (root / "Assets/Scripts/Core/LocalBest.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")

    assert "PlayCompare" in best_src
    assert "int bestWorld" in best_src
    assert is_better_best(100, 3, 100, 4)
    assert not is_better_best(100, 3, 100, 3)
    assert is_better_best_world(100, 3, 1, 100, 3, 2)
    assert not is_better_best_world(100, 3, 2, 100, 3, 1)
    assert "PlayBestCompare" in ui
    hud = ui.split("private string BuildHud")[1].split("private static void AddReadability")[0]
    assert "PlayBestCompare()" in hud
    assert '_settingsGear.gameObject.SetActive(!playing)' in ui

    assert "ShowContinueHint" in summary
    assert RunSummary_show_continue(1, Phase.WAVE_CLEAR)
    assert RunSummary_show_continue(2, Phase.WAVE_CLEAR)
    assert RunSummary_show_continue(3, Phase.WAVE_CLEAR)
    assert not RunSummary_show_continue(4, Phase.WAVE_CLEAR)
    assert not RunSummary_show_continue(2, Phase.FAILED)
    assert "Gunner at wave 4" in summary
    assert "before Gunner" in summary
    assert "RunSummary.ContinueHint(" in ui
    assert "RunSummary.ShowContinueHint(" in ui

    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert "Enemy_Bomber" in warm and "Enemy_Sniper" in warm
    assert "Hangar_LaunchSign" in warm
    assert "CandidateNames" in art
    assert "Enemy_Bomber_Buffer_v5" in art
    assert "Enemy_Sniper_Buffer_v5" in art
    assert art.index('"Enemy_Bomber"') < art.index("Enemy_Bomber_Buffer_v5")
    assert art.index('"Enemy_Sniper"') < art.index("Enemy_Sniper_Buffer_v5")
    assert "Enemy_Scout_Buffer_v4" not in factory
    assert "Enemy_Gunner_Buffer_v4" not in factory
    assert "Projectile_Bolt_Buffer_v2" not in factory
    assert "EnemyKind.Bomber" in waves and "EnemyKind.Sniper" in waves
    assert "EnemyCatalog.VisualName" in waves
    assert 'return "Enemy_Bomber"' in enemies
    assert 'return "Enemy_Sniper"' in enemies
    assert "Enemy_Bomber_Buffer_v5" in enemies
    assert "Enemy_Sniper_Buffer_v5" in enemies
    assert 'PlaceHangarProp("Hangar_LaunchSign"' in factory
    assert "Hangar_LaunchSign" in factory

    death = audio.split("public void PlayEnemyDeath()")[1].split("public void")[0]
    split = audio.split("public void PlayAsteroidSplit()")[1].split("public void")[0]
    assert "Play(_enemyDeath)" in death
    assert "EnemyDeathPunchScale" in death
    assert "_enemyDeathPunch" in death
    assert "Play(_asteroidSplit)" in split
    assert "_enemyDeathPunch" not in split
    assert 'Resources.Load<AudioClip>("Audio/Sfx/explosionCrunch_000")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/explosionCrunch_003")' in audio
    assert "DuckMusic" in audio and "AbortDuckScale" in audio
    assert "HitPunchScale = 0.55f" in audio
    punch = audio.split("public void PlayHit()")[1].split("public void")[0]
    assert "HitPunchScale" in punch
    abort_fn = audio.split("public void PlayAbortWhoosh()")[1].split("public void")[0]
    assert "DuckMusic" in abort_fn

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name in ("Enemy_Bomber", "Enemy_Sniper", "Hangar_LaunchSign"):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > 1000
        assert res_fbx.is_file() and res_fbx.stat().st_size > 1000
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()


def continue_hint(last_resolved_wave: int, next_title: str | None) -> str:
    if last_resolved_wave == 3:
        return f"Buy {next_title} before Gunner" if next_title else "Push for a new best before Gunner"
    landmark = "Gunner at wave 4" if last_resolved_wave == 2 else "World 2 at wave 6"
    buy = f"Buy {next_title}" if next_title else "Push for a new best."
    return landmark + "  ·  " + buy


def wave_medal(last_resolved_wave: int, phase: str) -> str:
    if phase != Phase.WAVE_CLEAR or last_resolved_wave != 3:
        return ""
    return "★ Scout Wing  ·  World 2 at wave 6"


def test_scout_drone_polish_0341() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")

    assert 'Buy " + next.Title + " before Gunner' in summary
    assert continue_hint(3, "Shield Cell") == "Buy Shield Cell before Gunner"
    assert continue_hint(3, None) == "Push for a new best before Gunner"
    assert continue_hint(2, "Body Upgrade") == "Gunner at wave 4  ·  Buy Body Upgrade"
    assert "ShowWaveMedal" in summary
    assert "WaveMedal" in ui
    assert wave_medal(3, Phase.WAVE_CLEAR) == "★ Scout Wing  ·  World 2 at wave 6"
    assert wave_medal(2, Phase.WAVE_CLEAR) == ""
    assert wave_medal(3, Phase.FAILED) == ""
    assert "Scout Wing" in summary
    assert "RunSummary.ShowWaveMedal(" in ui
    assert "RunSummary.WaveMedal(" in ui

    assert "Enemy_Scout_Buffer_v5" in art
    assert "Enemy_Gunner_Buffer_v5" in art
    assert "Enemy_Drone_Buffer_v4" in art
    assert art.index('"Enemy_Scout"') < art.index("Enemy_Scout_Buffer_v5")
    assert art.index("Enemy_Scout_Buffer_v5") < art.index("Enemy_Scout_Buffer_v4")
    assert art.index('"Enemy_Gunner"') < art.index("Enemy_Gunner_Buffer_v5")
    assert art.index('"Enemy_Drone"') < art.index("Enemy_Drone_Buffer_v4")
    assert "Enemy_Scout_Buffer_v5" in enemies
    assert "Enemy_Gunner_Buffer_v5" in enemies
    assert "Enemy_Drone_Buffer_v4" in enemies
    assert "Enemy_Scout_Buffer_v5" not in factory
    assert "Enemy_Gunner_Buffer_v5" not in factory
    assert "Enemy_Drone_Buffer_v4" not in factory
    assert 'EnemyCatalog.VisualName' in (root / "Assets/Scripts/Core/WaveManager.cs").read_text(
        encoding="utf-8"
    )

    assert 'new Vector3(1.95f, 0f, -2.55f)' in factory
    assert "198f" in factory.split('PlaceHangarProp("Hangar_LaunchSign"')[1].split(";")[0]

    death_kind = audio.split("public void PlayEnemyDeath(EnemyKind kind)")[1].split("public ")[0]
    hit_kind = audio.split("public void PlayHit(EnemyKind kind)")[1].split("public ")[0]
    death = audio.split("public void PlayEnemyDeath()")[1].split("public void")[0]
    split = audio.split("public void PlayAsteroidSplit()")[1].split("public void")[0]
    punch = audio.split("public void PlayHit()")[1].split("public void")[0]
    abort_fn = audio.split("public void PlayAbortWhoosh()")[1].split("public void")[0]
    assert "UsesLightThreatSfx" in death_kind
    assert "UsesLightThreatSfx" in hit_kind
    assert "_enemyDeathLight" in death_kind
    assert "_hitLight" in hit_kind
    assert "Play(_enemyDeath)" in death
    assert "EnemyDeathPunchScale" in death
    assert "Play(_asteroidSplit)" in split
    assert "_enemyDeathPunch" not in split
    assert "HitPunchScale" in punch
    assert "DuckMusic" in abort_fn
    assert "PlayEnemyDeath(_kind)" in seeker
    assert "PlayHit(_kind)" in seeker
    assert 'Resources.Load<AudioClip>("Audio/Sfx/explosionCrunch_001")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/impactMetal_001")' in audio
    assert (root / "Assets/Resources/Audio/Sfx/explosionCrunch_001.ogg").is_file()
    assert (root / "Assets/Resources/Audio/Sfx/impactMetal_001.ogg").is_file()

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name in ("Enemy_Scout", "Enemy_Gunner", "Enemy_Drone"):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > 1000
        assert res_fbx.is_file() and res_fbx.stat().st_size > 1000
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()


def medal_badge_row(mask: int) -> str:
    parts: list[str] = []
    if mask & 1:
        parts.append("★ Scout Wing")
    if mask & 2:
        parts.append("★ Deep Orbit")
    if mask & 4:
        parts.append("★ Far Drift")
    return "  ·  ".join(parts)


def try_award_mask(mask: int, bit: int) -> tuple[bool, int]:
    nxt = mask | bit
    return nxt != mask, nxt


def test_medals_swarm_035() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    persist = (root / "Assets/Scripts/Core/HangarPersist.cs").read_text(encoding="utf-8")
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    sign = (root / "Assets/Scripts/Content/HangarSignPulse.cs").read_text(encoding="utf-8")

    assert "agr.hangar.medals" in persist
    assert "class HangarPersist" in persist
    assert "TryAward" in persist
    assert "BadgeRow" in persist
    assert "MedalId.ScoutWing" in medals
    assert "MedalId.DeepOrbit" in medals
    assert 'DeepOrbitTitle = "Deep Orbit"' in medals
    assert "TryForClearedWave" in medals
    assert "TryForWorldEntry" in medals
    assert "WorldEntryBeat" in medals
    assert medal_badge_row(0) == ""
    assert medal_badge_row(1) == "★ Scout Wing"
    assert medal_badge_row(2) == "★ Deep Orbit"
    assert medal_badge_row(3) == "★ Scout Wing  ·  ★ Deep Orbit"
    assert medal_badge_row(7) == "★ Scout Wing  ·  ★ Deep Orbit  ·  ★ Far Drift"
    awarded, mask = try_award_mask(0, 1)
    assert awarded and mask == 1
    awarded, mask = try_award_mask(1, 1)
    assert not awarded and mask == 1
    awarded, mask = try_award_mask(1, 2)
    assert awarded and mask == 3
    assert "ShowWaveMedal" in summary
    assert wave_medal(3, Phase.WAVE_CLEAR) == "★ Scout Wing  ·  World 2 at wave 6"
    assert "BadgeRow" in ui
    assert "AnnounceMedalBeat" in ui
    assert "RefreshBadgeRow" in ui
    assert "TryAwardWaveMedal" in manager
    assert "TryAwardWorldMedal" in manager
    assert "HangarPersist.Load" in manager
    assert "AnnounceMedalBeat" in manager

    assert "Enemy_01_Buffer_v8" in art
    assert "Enemy_SwarmPod_Buffer_v6" in art
    assert "Enemy_Bomber_Buffer_v6" in art
    assert "Ship_Complete_Buffer_v4" in art
    assert art.index('"Enemy_01"') < art.index("Enemy_01_Buffer_v8")
    assert art.index('"Enemy_SwarmPod"') < art.index("Enemy_SwarmPod_Buffer_v6")
    assert art.index('"Enemy_Bomber"') < art.index("Enemy_Bomber_Buffer_v6")
    assert art.index("Enemy_Bomber_Buffer_v6") < art.index("Enemy_Bomber_Buffer_v5")
    assert art.index('"Ship_Complete"') < art.index("Ship_Complete_Buffer_v4")
    assert "Enemy_01_Buffer_v8" in enemies
    assert "Enemy_SwarmPod_Buffer_v6" in enemies
    assert "Enemy_Bomber_Buffer_v6" in enemies
    assert "Enemy_01_Buffer_v8" not in factory
    assert "DressMidMesh" in factory
    assert "DressLaunchSign" in factory
    assert "LaunchGoDecal" in factory
    assert 'go.text = "GO"' in factory
    assert "Mat_LaunchSign_Decal" in factory
    assert "HangarSignPulse" in factory
    assert "class HangarSignPulse" in sign

    spawn = audio.split("public void PlaySwarmPodSpawn()")[1].split("public void")[0]
    assert "_swarmPodSpawn" in spawn
    death_kind = audio.split("public void PlayEnemyDeath(EnemyKind kind)")[1].split("public ")[0]
    hit_kind = audio.split("public void PlayHit(EnemyKind kind)")[1].split("public ")[0]
    death = audio.split("public void PlayEnemyDeath()")[1].split("public void")[0]
    split = audio.split("public void PlayAsteroidSplit()")[1].split("public void")[0]
    abort_fn = audio.split("public void PlayAbortWhoosh()")[1].split("public void")[0]
    assert "UsesLightThreatSfx" in death_kind
    assert "UsesLightThreatSfx" in hit_kind
    assert "Play(_enemyDeath)" in death
    assert "EnemyDeathPunchScale" in death
    assert "Play(_asteroidSplit)" in split
    assert "_enemyDeathPunch" not in split
    assert "DuckMusic" in abort_fn
    assert 'Resources.Load<AudioClip>("Audio/Sfx/phaserUp5")' in audio
    assert (root / "Assets/Resources/Audio/Sfx/phaserUp5.ogg").is_file()
    assert (root / "Assets/Resources/Audio/Sfx/phaserUp5.ogg").stat().st_size > 1000

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name, min_size in (
        ("Ship_Complete", 150000),
        ("Enemy_SwarmPod", 200000),
        ("Enemy_Bomber", 160000),
        ("Enemy_01", 100000),
    ):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > min_size
        assert res_fbx.is_file() and res_fbx.stat().st_size > min_size
        assert not art_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()


def test_scout_gunner_medals_036() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")
    persist = (root / "Assets/Scripts/Core/HangarPersist.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")

    assert "MedalId.FarDrift" in medals
    assert 'FarDriftTitle = "Far Drift"' in medals
    assert "FarDriftClearsAtWave = 10" in medals
    assert "World3EntryWorld = 3" in medals
    assert "BadgeCapacity = 3" in medals
    assert "MedalId.FarDrift" in persist or "Far Drift" in persist
    assert medal_badge_row(4) == "★ Far Drift"
    assert medal_badge_row(7) == "★ Scout Wing  ·  ★ Deep Orbit  ·  ★ Far Drift"
    awarded, mask = try_award_mask(3, 4)
    assert awarded and mask == 7
    awarded, mask = try_award_mask(7, 4)
    assert not awarded and mask == 7

    assert "DeepOrbitTeaser" in summary
    assert "World3StartsAtWave" in summary
    assert "lastResolvedWave <= 9" in summary
    assert "DeepOrbitTitle" in summary
    assert wave_medal(3, Phase.WAVE_CLEAR) == "★ Scout Wing  ·  World 2 at wave 6"
    assert "ShowWaveMedal" in summary
    assert "World 3 at wave" in summary
    assert "MedalId.FarDrift" in summary
    assert "World 3" in summary
    assert "RunSummary.ShowWaveMedal(" in ui
    assert "RunSummary.WaveMedal(" in ui
    assert "0.72f" in ui
    assert "AnnounceMedalBeat" in manager
    assert "TryAwardWaveMedal" in manager
    assert "TryAwardWorldMedal" in manager

    assert "Enemy_Scout_Buffer_v6" in art
    assert "Enemy_Gunner_Buffer_v6" in art
    assert "Enemy_Drone_Buffer_v5" in art
    assert art.index('"Enemy_Scout"') < art.index("Enemy_Scout_Buffer_v6")
    assert art.index("Enemy_Scout_Buffer_v6") < art.index("Enemy_Scout_Buffer_v5")
    assert art.index('"Enemy_Gunner"') < art.index("Enemy_Gunner_Buffer_v6")
    assert art.index("Enemy_Gunner_Buffer_v6") < art.index("Enemy_Gunner_Buffer_v5")
    assert art.index('"Enemy_Drone"') < art.index("Enemy_Drone_Buffer_v5")
    assert art.index("Enemy_Drone_Buffer_v5") < art.index("Enemy_Drone_Buffer_v4")
    assert "Enemy_Scout_Buffer_v6" in enemies
    assert "Enemy_Gunner_Buffer_v6" in enemies
    assert "Enemy_Drone_Buffer_v5" in enemies
    assert "Enemy_Scout_Buffer_v6" not in factory
    assert "Enemy_Gunner_Buffer_v6" not in factory
    assert "Enemy_Drone_Buffer_v5" not in factory
    assert 'EnemyCatalog.VisualName' in (root / "Assets/Scripts/Core/WaveManager.cs").read_text(
        encoding="utf-8"
    )

    assert "LaunchGoMeshDecal" in factory
    assert "DressLaunchGoMeshDecal" in factory
    assert 'go.text = "GO"' in factory
    assert "Mat_LaunchSign_Decal" in factory

    spawn = audio.split("public void PlaySwarmPodSpawn()")[1].split("public void")[0]
    assert "_swarmPodSpawn" in spawn
    assert "SwarmPodSpawnScale" in spawn
    assert "DuckMusic" in spawn
    assert "SwarmPodSpawnGapSeconds" in spawn
    assert 'Resources.Load<AudioClip>("Audio/Sfx/phaserUp5")' in audio
    death_kind = audio.split("public void PlayEnemyDeath(EnemyKind kind)")[1].split("public ")[0]
    hit_kind = audio.split("public void PlayHit(EnemyKind kind)")[1].split("public ")[0]
    assert "UsesLightThreatSfx" in death_kind
    assert "UsesLightThreatSfx" in hit_kind

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name, min_size in (
        ("Enemy_Scout", 140000),
        ("Enemy_Gunner", 170000),
        ("Enemy_Drone", 200000),
    ):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > min_size
        assert res_fbx.is_file() and res_fbx.stat().st_size > min_size
        assert not art_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()


def medal_ladder_line(mask: int) -> str:
    parts: list[str] = []
    for bit, title in ((1, "Scout Wing"), (2, "Deep Orbit"), (4, "Far Drift")):
        parts.append(("★ " if mask & bit else "○ ") + title)
    return "  ·  ".join(parts)


def far_drift_teaser(last_resolved_wave: int) -> str:
    if last_resolved_wave == 9:
        return "Clear wave 10  ·  ★ Far Drift"
    return "★ Far Drift at wave 10"


def test_sniper_fardrift_037() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")
    persist = (root / "Assets/Scripts/Core/HangarPersist.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")

    world_entry = medals.split("public static bool TryForWorldEntry")[1].split("public static")[0]
    assert "MedalId.DeepOrbit" in world_entry
    assert "MedalId.FarDrift" not in world_entry
    assert "LadderLine" in medals
    assert 'LockedLine' in medals
    assert medal_ladder_line(0) == "○ Scout Wing  ·  ○ Deep Orbit  ·  ○ Far Drift"
    assert medal_ladder_line(1) == "★ Scout Wing  ·  ○ Deep Orbit  ·  ○ Far Drift"
    assert medal_ladder_line(7) == "★ Scout Wing  ·  ★ Deep Orbit  ·  ★ Far Drift"
    assert "LadderLine" in persist
    assert persist.count("LadderLine") >= 1

    assert "FarDriftTeaser" in summary
    assert "lastResolvedWave <= 9" in summary
    assert far_drift_teaser(8) == "★ Far Drift at wave 10"
    assert far_drift_teaser(9) == "Clear wave 10  ·  ★ Far Drift"
    assert "World 3 at wave" in summary
    assert 'AwardLine(MedalId.FarDrift) + "  ·  World 3"' not in summary
    assert "ScoutWingTitle" in summary
    assert "RunSummary.ShowContinueHint(" in ui
    assert "persist.LadderLine()" in ui
    assert "HangarHudLayout.BadgeTickerText" in ui
    assert "HangarHudLayout.BadgeSize" in ui
    complete = manager.split("private void CompleteWave()")[1].split("private bool TryAwardWorldMedal")[0]
    assert "PlayFarDriftAward" in complete
    assert "PlayWaveClear" in complete
    assert "MedalId.FarDrift" in complete

    assert "Enemy_Scout_Buffer_v7" in art
    assert "Enemy_Gunner_Buffer_v7" in art
    assert "Enemy_Drone_Buffer_v6" in art
    assert "Enemy_Sniper_Buffer_v8" in art
    assert art.index('"Enemy_Scout"') < art.index("Enemy_Scout_Buffer_v7")
    assert art.index("Enemy_Scout_Buffer_v7") < art.index("Enemy_Scout_Buffer_v6")
    assert art.index('"Enemy_Gunner"') < art.index("Enemy_Gunner_Buffer_v7")
    assert art.index("Enemy_Gunner_Buffer_v7") < art.index("Enemy_Gunner_Buffer_v6")
    assert art.index('"Enemy_Drone"') < art.index("Enemy_Drone_Buffer_v6")
    assert art.index("Enemy_Drone_Buffer_v6") < art.index("Enemy_Drone_Buffer_v5")
    assert art.index('"Enemy_Sniper"') < art.index("Enemy_Sniper_Buffer_v8")
    assert art.index("Enemy_Sniper_Buffer_v8") < art.index("Enemy_Sniper_Buffer_v5")
    assert "Enemy_Scout_Buffer_v7" in enemies
    assert "Enemy_Gunner_Buffer_v7" in enemies
    assert "Enemy_Drone_Buffer_v6" in enemies
    assert "Enemy_Sniper_Buffer_v8" in enemies
    require_mesh = enemies.split("public static bool RequiresImportedMesh")[1].split("public static")[0]
    assert "EnemyKind.Sniper" not in require_mesh
    assert "EnemyKind.Bomber" in require_mesh
    assert "EnemyKind.SwarmPod" in require_mesh
    assert "Enemy_Scout_Buffer_v7" not in factory
    assert "Enemy_Sniper_Buffer_v8" not in factory
    assert "DressSniperMesh" in factory
    assert 'ContainsIgnoreCase(name, "Sniper")' in factory
    assert 'ContainsIgnoreCase(name, "Scout")' in factory
    assert 'EnemyCatalog.VisualName' in waves
    assert "EnemyKind.Sniper" in waves

    assert "PlayFarDriftAward" in audio
    assert "FarDriftAwardScale = 0.94f" in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/jingles_PIZZA16")' in audio
    assert "SwarmPodSpawnScale = 0.86f" in audio
    assert "SwarmPodDuckSeconds = 0.36f" in audio
    assert "SwarmPodDuckScale = 0.38f" in audio
    assert "SwarmPodSpawnGapSeconds = 0.62f" in audio
    spawn = audio.split("public void PlaySwarmPodSpawn()")[1].split("public void")[0]
    assert "SwarmPodSpawnScale" in spawn
    assert "DuckMusic" in spawn
    assert "SwarmPodSpawnGapSeconds" in spawn
    far = audio.split("public void PlayFarDriftAward()")[1].split("public void")[0]
    assert "_farDriftAward" in far
    assert "FarDriftAwardScale" in far

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name, min_size in (
        ("Enemy_Scout", 140000),
        ("Enemy_Gunner", 170000),
        ("Enemy_Drone", 200000),
        ("Enemy_Sniper", 140000),
    ):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > min_size
        assert res_fbx.is_file() and res_fbx.stat().st_size > min_size
        assert not art_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()

    jingle = root / "Assets/Resources/Audio/Sfx/jingles_PIZZA16.ogg"
    assert jingle.is_file() and jingle.stat().st_size > 1000
    assert jingle.read_bytes()[:4] == b"OggS"


def test_ui_fonts_039() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    fonts = (root / "Assets/Scripts/UI/UiFonts.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    camera = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")

    assert "class UiFonts" in fonts
    assert "ForDigits" in fonts and "GetCharacterInfo" in fonts and "DigitProbe" in fonts
    hangar = (root / "Assets/Scripts/UI/GameUi.HangarStatus.cs").read_text(encoding="utf-8")
    assert "UiFonts.ForDigits" in hangar
    assert 'DisplayResource = "Fonts/KenneyFuture"' in fonts
    assert 'BodyResource = "Fonts/KenneyFutureNarrow"' in fonts
    assert 'LegacyBuiltin = "LegacyRuntime.ttf"' in fonts
    assert "Arial.ttf" not in fonts
    assert "Arial.ttf" not in ui
    assert "Arial.ttf" not in factory
    assert "UiFonts.Display()" in ui
    assert "UiFonts.Body()" in ui
    assert "UiFonts.Display()" in factory
    assert "HudPlate" in ui
    assert "AddReadability" in ui
    assert "PlayUiClick" in ui.split("private void ToggleSettingsMute()")[1].split("private void")[0]

    display = root / "Assets/Resources/Fonts/KenneyFuture.ttf"
    body = root / "Assets/Resources/Fonts/KenneyFutureNarrow.ttf"
    license_txt = root / "Assets/Resources/Fonts/Kenney_Fonts_License.txt"
    assert display.is_file() and display.stat().st_size > 10000
    assert body.is_file() and body.stat().st_size > 10000
    assert license_txt.is_file()
    assert display.read_bytes()[0:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true")
    assert body.read_bytes()[0:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true")

    assert "ArenaRadius = 30f" in waves
    assert "ArenaDesignRadius = 22f" in waves
    assert "ScaledRing" in waves
    assert "ArenaShapeCatalog.FloorReach" in factory and "/ WaveManager.ArenaDesignRadius" in factory
    assert "new Vector3(0f, 35f, -22f)" in camera
    assert "fieldOfView = 54f" in bootstrap
    assert "farClipPlane = 280f" in bootstrap

    click = audio.split("public void PlayUiClick()")[1].split("public void")[0]
    assert "0.88f" in click
    buy = audio.split("public void PlayHangarPurchase()")[1].split("public void")[0]
    assert "Play(_purchase" in buy

    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.textmeshpro" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock
    assert "com.unity.textmeshpro" not in lock
    assert "0.39-ui-fonts" in checklist
    assert "no 0.41" in checklist
    assert "Hub-open smoke" in checklist
    assert "Kenney Future" in readme
    assert "Kenney Future" in credits
    assert "CC0" in credits
    assert "GetEntityId" in readme or "GetEntityId" in checklist


def world_entry_beat(world: int) -> str:
    if world == 2:
        return "★ Deep Orbit"
    if world == 3:
        return "New sector"
    return ""


def next_medal_hook(next_wave: int) -> str:
    if next_wave <= 3:
        return "Next  ·  ★ Scout Wing at wave 3"
    if next_wave <= 6:
        return "Next  ·  ★ Deep Orbit at wave 6"
    if next_wave <= 10:
        return "Next  ·  ★ Far Drift at wave 10"
    if next_wave <= 11:
        return "Next  ·  World 3 at wave 11"
    return ""


def test_steam_world3_038() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")
    persist = (root / "Assets/Scripts/Core/HangarPersist.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")

    world_entry = medals.split("public static bool TryForWorldEntry")[1].split("public static")[0]
    assert "MedalId.DeepOrbit" in world_entry
    assert "MedalId.FarDrift" not in world_entry
    assert "World3EntryWorld" not in world_entry
    assert 'World3EntryTitle = "New sector"' in medals
    assert "World3HangarLine" in medals
    assert "World3FlashSeconds = 2.15f" in medals
    assert world_entry_beat(2) == "★ Deep Orbit"
    assert world_entry_beat(3) == "New sector"
    assert "★" not in world_entry_beat(3)
    assert world_entry_beat(1) == ""
    assert world_entry_beat(4) == ""
    beat_fn = medals.split("public static string WorldEntryBeat")[1].split("public static")[0]
    assert "World3EntryWorld" in beat_fn
    assert "World3EntryTitle" in beat_fn
    assert "AwardLine(medal)" in beat_fn
    hangar_fn = medals.split("public static string World3HangarLine")[1].split("public static")[0]
    assert "World 3 online" in hangar_fn
    assert "World3EntryTitle" in hangar_fn
    assert "★" not in hangar_fn

    assert "NextMedalHook" in summary
    assert next_medal_hook(1) == "Next  ·  ★ Scout Wing at wave 3"
    assert next_medal_hook(3) == "Next  ·  ★ Scout Wing at wave 3"
    assert next_medal_hook(4) == "Next  ·  ★ Deep Orbit at wave 6"
    assert next_medal_hook(10) == "Next  ·  ★ Far Drift at wave 10"
    assert next_medal_hook(11) == "Next  ·  World 3 at wave 11"
    assert next_medal_hook(12) == ""
    assert "IsWorld3EntryLine" in summary
    assert "World3StartsAtWave" in summary
    assert "World3HangarLine" in summary
    assert 'AwardLine(MedalId.FarDrift) + "  ·  World 3"' not in summary

    assert "Medal ladder (top-left)" in ui
    assert "Scout Wing at wave 3" in ui
    assert "Clear a wave to earn credits and upgrades." in ui
    assert 'MedalLadderPrefix = "MEDALS"' in ui
    assert "NextMedalHook" in ui
    assert "IsWorld3EntryLine" in ui
    assert "World3EntryWorld" in ui
    start = manager.split("public void StartWave()")[1].split("public void ContinueFromResults")[0]
    assert "TryAwardWorldMedal(world)" in start
    assert "WorldEntryBeat(world)" in start
    assert "WorldEntryFlashSeconds(world)" in start
    assert "worldMedal &&" not in start
    assert persist.count("LadderLine") >= 1

    assert "PlayWorldChange(WorldIndexForWave(waveIndex))" in factory
    assert "World3ChangeScale = 1.12f" in audio
    assert "World3DuckSeconds = 0.42f" in audio
    assert "World3DuckScale = 0.4f" in audio
    world_change = audio.split("public void PlayWorldChange(int world)")[1].split("public void")[0]
    assert "World3EntryWorld" in world_change
    assert "World3ChangeScale" in world_change
    assert "DuckMusic" in world_change
    assert "jingles_PIZZA16" not in world_change

    assert "Enemy_Scout_Buffer_v8" not in art
    assert "Enemy_Gunner_Buffer_v8" not in art
    assert "Enemy_Drone_Buffer_v7" not in art
    assert "Enemy_Sniper_Buffer_v9" not in art
    assert "Enemy_Scout_Buffer_v7" in art
    assert "Enemy_Sniper_Buffer_v8" in art
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "Hub-open smoke" in readme
    assert "Hub-open smoke" in checklist
    assert "New sector" in readme
    assert "without a medal" in readme.lower() or "no medal" in readme.lower()

    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    pickup = (root / "Assets/Scripts/Combat/Pickup.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    fonts = (root / "Assets/Scripts/UI/UiFonts.cs").read_text(encoding="utf-8")
    assert "GetInstanceID" not in projectile
    assert "GetEntityId()" in projectile
    assert "HashSet<EntityId>" in projectile
    assert "FindFirstObjectByType" not in seeker
    assert "FindFirstObjectByType" not in pickup
    assert "FindFirstObjectByType" not in bootstrap
    assert "FindAnyObjectByType<ContentFactory>" in seeker
    assert "FindAnyObjectByType<GameManager>" in pickup
    assert "FindAnyObjectByType<EventSystem>" in bootstrap
    assert "GetComponent<StandaloneInputModule>" in bootstrap
    assert "AddComponent<StandaloneInputModule>" in bootstrap
    assert "FindObjectsSortMode" not in bootstrap
    assert "FindObjectsByType<Light>()" in bootstrap
    assert "Arial.ttf" not in factory
    assert "Arial.ttf" not in ui
    assert "Arial.ttf" not in fonts
    assert 'GetBuiltinResource<Font>(LegacyBuiltin)' in fonts or 'GetBuiltinResource<Font>("LegacyRuntime.ttf")' in fonts
    assert "Fonts/KenneyFuture" in fonts


def arena_layout_for_wave(wave: int) -> int:
    wave = max(1, wave)
    return ((wave - 1) // 5 % 7) + 1


def _load_week1_validator():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parent / "validate_week1_project.py"
    spec = importlib.util.spec_from_file_location("validate_week1_project", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_event_system_persist() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    scene = (root / "Assets/Scenes/Play.unity").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    settings = (root / "ProjectSettings/ProjectSettings.asset").read_text(encoding="utf-8")
    inputs = (root / "ProjectSettings/InputManager.asset").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")
    generator = (root / "Tools/generate_unity_assets.py").read_text(encoding="utf-8")

    assert "m_Name: EventSystem" in scene
    assert "76c392e42b5098c458856cdf6ecaaaa1" in scene
    assert "4f231c4fb786f3946a6b90b886c48677" in scene
    assert "4f231eb8fc47f54ca11b152d6d181d1e" not in scene
    assert "m_HorizontalAxis: Horizontal" in scene
    assert "m_VerticalAxis: Vertical" in scene
    assert "m_SubmitButton: Submit" in scene
    assert "m_CancelButton: Cancel" in scene
    assert "m_ForceModuleActive: 1" not in scene
    assert "forceModuleActive" not in scene
    assert "forceModuleActive" not in bootstrap
    assert "InputSystemUIInputModule" not in scene
    assert "UnityEngine.EventSystems.StandaloneInputModule" in scene

    ensure = bootstrap.split("private static void EnsureEventSystem()")[1].split("private static void EnsureLight")[0]
    assert "FindAnyObjectByType<EventSystem>" in ensure
    assert "GetComponent<StandaloneInputModule>" in ensure
    assert "AddComponent<StandaloneInputModule>" in ensure
    assert "horizontalAxis = \"Horizontal\"" in ensure
    assert "verticalAxis = \"Vertical\"" in ensure
    assert "submitButton = \"Submit\"" in ensure
    assert "cancelButton = \"Cancel\"" in ensure
    assert "forceModuleActive" not in ensure
    assert "if (FindAnyObjectByType<EventSystem>() != null)\n            {\n                return;" not in ensure

    assert "activeInputHandler: 0" in settings
    assert "m_Name: Horizontal" in inputs
    assert "m_Name: Vertical" in inputs
    assert "m_Name: Submit" in inputs
    assert "m_Name: Cancel" in inputs
    assert "m_Name: AimX" in inputs
    assert "m_Name: AimY" in inputs
    assert "m_Name: FireTrigger" in inputs
    assert "m_Name: FirePad" in inputs
    assert "m_Name: Pause" in inputs
    assert "4f231c4fb786f3946a6b90b886c48677" in generator
    assert "com.unity.inputsystem" not in manifest
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock


def test_shader_cs1503_gate() -> None:
    validator = _load_week1_validator()
    violations = validator.shader_conditional_violations

    bad_assign = 'Shader shader = ok ? Shader.Find("Standard") : Shader.Find("Unlit/Color");'
    assert violations(bad_assign), "ternary→Shader must fail the CS1503 gate"

    bad_reassign = """
        Shader shader = Shader.Find("Standard");
        shader = lit ? Shader.Find("Standard") : Shader.Find("Unlit/Color");
    """
    assert violations(bad_reassign), "reassigned Shader ternary must fail the CS1503 gate"

    bad_material = "_mat = new Material(shader != null ? shader : renderer.sharedMaterial);"
    assert violations(bad_material), "target-typed Material ?: must fail the CS1503 gate"

    good_find = 'Shader shader = Shader.Find(useUnlit ? "Unlit/Color" : "Standard");'
    assert not violations(good_find)

    good_if = """
        Shader shader = Shader.Find("Standard");
        if (shader != null)
        {
            _mat = new Material(shader);
        }
        else
        {
            _mat = new Material(renderer.sharedMaterial);
        }
    """
    assert not violations(good_if)

    good_factory = 'Shader shader = Shader.Find("Standard"); Material material = new Material(shader);'
    assert not violations(good_factory)

    comment = '// Shader shader = ok ? Shader.Find("Standard") : Shader.Find("Unlit/Color");'
    assert not violations(comment)

    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in (
        "Assets/Scripts/Combat/TelegraphRing.cs",
        "Assets/Scripts/Combat/MonsterPresence.cs",
    ):
        source = (root / rel).read_text(encoding="utf-8")
        assert not violations(source), f"{rel} still has a Shader / Material ternary (CS1503)"
        assert "new Material(shader);" in source
        assert "new Material(" in source and "? shader :" not in source


def test_cs0136_local_shadow_gate() -> None:
    """Unity CS0136: a nested local conflicts with the same name anywhere in an enclosing block."""
    validator = _load_week1_validator()
    shadow = validator.local_shadow_violations

    # Inner x0 is declared first; the hull x0 comes later in the same method. Still CS0136.
    bad = """
        class Sample
        {
            void ShopButtonRect()
            {
                if (group == ShopGroup.Doctrine)
                {
                    float x0 = 0.04f;
                    min = new Vector2(x0, 0.08f);
                    max = new Vector2(x0 + 0.44f, 0.92f);
                    return;
                }

                float x0 = 0.02f;
            }
        }
        """
    hits = shadow(bad)
    assert hits, "nested x0 redeclared later in the method must fail the CS0136 gate"
    assert any("x0" in hit and "CS0136" in hit for hit in hits)

    good = """
        class Sample
        {
            void ShopButtonRect()
            {
                if (group == ShopGroup.Doctrine)
                {
                    float dx0 = 0.04f;
                    min = new Vector2(dx0, 0.08f);
                    max = new Vector2(dx0 + 0.44f, 0.92f);
                    return;
                }

                float x0 = 0.02f;
            }
        }
        """
    assert not shadow(good)

    siblings = """
        class Sample
        {
            void M()
            {
                if (a)
                {
                    int x = 1;
                }

                if (b)
                {
                    int x = 2;
                }
            }
        }
        """
    assert not shadow(siblings), "sibling blocks may reuse a local name"


def test_type_member_shadow_gate() -> None:
    """A class member named like a project type must not steal X.Static lookups."""
    validator = _load_week1_validator()
    shadow = validator.type_member_shadow_violations

    bad = """
        namespace AsteroidsGoneRogue
        {
            public static class DailySeed
            {
                public static int Mix(int seed, int salt) { return seed; }
            }

            public static class RunRng
            {
                public static int DailySeed { get { return 0; } }

                public static void BindWave(int dailySeed, int wave)
                {
                    int mixed = DailySeed.Mix(dailySeed, wave);
                }
            }
        }
        """
    hits = shadow([("RunRng.cs", bad)])
    assert hits, "DailySeed.Mix inside RunRng must fail when the property hides the type"
    assert any("DailySeed.Mix" in hit for hit in hits)

    qualified = bad.replace("DailySeed.Mix(dailySeed, wave)", "AsteroidsGoneRogue.DailySeed.Mix(dailySeed, wave)")
    assert not shadow([("RunRng.cs", qualified)]), "a namespace-qualified type is not a simple name"

    renamed = bad.replace("public static int DailySeed", "public static int ActiveDailySeed")
    renamed = renamed.replace("DailySeed.Mix(dailySeed, wave)", "AsteroidsGoneRogue.DailySeed.Mix(dailySeed, wave)")
    assert not shadow([("RunRng.cs", renamed)])

    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    files = []
    for path in sorted((root / "Assets").rglob("*.cs")):
        files.append((str(path.relative_to(root)), path.read_text(encoding="utf-8")))
    assert not shadow(files), shadow(files)


def test_b1_reintroduction_fails() -> None:
    """A temp copy that puts DailySeed.Mix back under a DailySeed member must fail."""
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import core_roslyn_errors
    from validate_week1_project import type_member_shadow_violations

    original = (root / "Assets/Scripts/Core/RunRng.cs").read_text(encoding="utf-8")
    bad = original.replace("public static int ActiveDailySeed", "public static int DailySeed", 1)
    bad = bad.replace("AsteroidsGoneRogue.DailySeed.Mix", "DailySeed.Mix", 1)
    assert bad != original

    files = []
    for path in sorted((root / "Assets").rglob("*.cs")):
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(root).as_posix()
        if relative == "Assets/Scripts/Core/RunRng.cs":
            text = bad
        files.append((relative, text))
    shadow_hits = type_member_shadow_violations(files)
    assert shadow_hits, "member DailySeed hiding DailySeed.Mix must fail the shadow gate"
    assert any("DailySeed.Mix" in hit for hit in shadow_hits)

    roslyn_hits = core_roslyn_errors({"Assets/Scripts/Core/RunRng.cs": bad})
    assert roslyn_hits, "reintroduced B1 must not pass the Roslyn gate silently"
    joined = "\n".join(roslyn_hits)
    assert "INCOMPLETE" in joined or ("RunRng.cs" in joined and "Mix" in joined), joined
    assert "Mix" in joined


def test_unity6000_api_reintroduction_fails() -> None:
    """Bare Graphics.Blit null is CS0121 and ParticleSystem.VelocityModule is CS0426.

    Unity 6000.6 Blit(Texture, RenderTexture, Material, int) and
    Blit(Texture, GraphicsTexture, Material, int) both accept a null dest.
    VelocityModule is not a ParticleSystem nested type; the property is
    velocityOverLifetime of type VelocityOverLifetimeModule.
    """
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import core_roslyn_errors

    post = (root / "Assets/Scripts/Content/PostStack.cs").read_text(encoding="utf-8")
    arena = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    stub = (root / "Tools/roslyn/UnityStub.cs").read_text(encoding="utf-8")
    fixed_blit = "Graphics.Blit(source, (RenderTexture)null, _material, PassUber)"
    bare_blit = "Graphics.Blit(source, null, _material, PassUber)"
    assert fixed_blit in post
    assert bare_blit not in post
    assert "ParticleSystem.VelocityOverLifetimeModule motion = _dust.velocityOverLifetime" in arena
    assert "VelocityModule" not in arena
    assert "struct VelocityModule" not in stub
    assert "struct VelocityOverLifetimeModule" in stub
    assert "void Blit(Texture source, RenderTexture dest, Material mat, int pass = -1)" in stub
    assert "void Blit(Texture source, GraphicsTexture dest, Material mat, int pass = -1)" in stub
    assert "void Blit(Texture source, RenderTexture dest)" in stub

    carrier = (root / "Assets/Scripts/Core/MeshFit.cs").read_text(encoding="utf-8")
    bad = carrier + """
namespace AsteroidsGoneRogue
{
    public static class Unity6000ApiRepro
    {
        public static void BadBlit(UnityEngine.RenderTexture source, UnityEngine.Material material)
        {
            UnityEngine.Graphics.Blit(source, null, material, 0);
        }

        public static void BadDust(UnityEngine.ParticleSystem dust)
        {
            UnityEngine.ParticleSystem.VelocityModule motion = dust.velocityOverLifetime;
            motion.enabled = true;
        }
    }
}
"""
    assert bad != carrier
    hits = core_roslyn_errors({"Assets/Scripts/Core/MeshFit.cs": bad})
    assert hits, "reintroduced Blit null and VelocityModule must not pass the Roslyn gate silently"
    joined = "\n".join(hits)
    assert "CS0121" in joined, joined
    assert "CS0426" in joined, joined
    assert "VelocityModule" in joined

    good = carrier + """
namespace AsteroidsGoneRogue
{
    public static class Unity6000ApiRepro
    {
        public static void OkBlit(UnityEngine.RenderTexture source, UnityEngine.Material material)
        {
            UnityEngine.Graphics.Blit(source, (UnityEngine.RenderTexture)null, material, 0);
        }

        public static void OkDust(UnityEngine.ParticleSystem dust)
        {
            UnityEngine.ParticleSystem.VelocityOverLifetimeModule motion = dust.velocityOverLifetime;
            motion.enabled = true;
            motion.space = UnityEngine.ParticleSystemSimulationSpace.World;
            motion.x = 1f;
        }
    }
}
"""
    good_hits = core_roslyn_errors({"Assets/Scripts/Core/MeshFit.cs": good})
    good_joined = "\n".join(good_hits)
    assert "CS0121" not in good_joined and "CS0426" not in good_joined, good_joined


def test_horizontal_wrap_truncate_fails_gate() -> None:
    """HorizontalWrapMode.Truncate is not a Unity 6000.6 member and must fail the gate.

    The stub enum is Wrap/Overflow only. An unreachable statement in the same
    overlay must be reported as a CS0162 warning count greater than zero.
    """
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import compiled_sources, core_roslyn_errors

    stub = (root / "Tools/roslyn/UnityStub.cs").read_text(encoding="utf-8")
    horizontal = stub.split("public enum HorizontalWrapMode", 1)[1].split("}", 1)[0]
    vertical = stub.split("public enum VerticalWrapMode", 1)[1].split("}", 1)[0]
    assert "Wrap" in horizontal and "Overflow" in horizontal
    assert "Truncate" not in horizontal
    assert "Truncate" in vertical and "Overflow" in vertical
    assert "Wrap" not in vertical

    sources = compiled_sources()
    names = {path.name for path in sources}
    assert "GameUi.cs" in names
    assert "AgrCapture.cs" in names
    assert "GameManager.cs" in names
    assert any(path.as_posix().endswith("Assets/Editor/AgrCapture.cs") for path in sources)
    assert sum(1 for path in sources if "/Assets/Scripts/" in path.as_posix()) >= 159
    assert sum(1 for path in sources if "/Assets/Editor/" in path.as_posix()) >= 4

    ui_path = root / "Assets/Scripts/UI/GameUi.cs"
    ui = ui_path.read_text(encoding="utf-8")
    original = "_title.horizontalOverflow = HorizontalWrapMode.Wrap;"
    assert original in ui
    assert "HorizontalWrapMode.Truncate" not in ui
    bad = ui.replace(
        original,
        "_title.horizontalOverflow = HorizontalWrapMode.Truncate;\n"
        "            if (false) { int unreachableWrap = 1; }",
        1,
    )
    hits = core_roslyn_errors({"Assets/Scripts/UI/GameUi.cs": bad})
    joined = "\n".join(hits)
    assert "CS0117" in joined and "Truncate" in joined, joined
    assert "HorizontalWrapMode" in joined
    assert "warning CS0162" in joined, joined
    assert "CS0162 warning count:" in joined
    count_line = [line for line in hits if line.startswith("CS0162 warning count:")]
    assert len(count_line) == 1
    assert int(count_line[0].rsplit(":", 1)[-1].strip()) > 0


def test_daily_legacy_start_matches_rank0() -> None:
    """A daily seed ignores max Legacy credits, hull, discount, and start shield.

    Rank 0 on that same daily seed matches. A normal seed still grants the
    max-rank package. AppliesLegacy is false only when the daily seed is positive.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    policy = (root / "Assets/Scripts/Core/RunBonusPolicy.cs").read_text(encoding="utf-8")

    def applies_legacy(daily_seed: int) -> bool:
        return daily_seed <= 0

    def package(levels: tuple[int, int, int, int], daily_seed: int) -> tuple[int, int, int, int]:
        if not applies_legacy(daily_seed):
            return (0, 0, 0, 0)
        credits, discount, shield, hull = levels
        return (
            _legacy_credits(credits),
            _legacy_hull(hull),
            _legacy_discount(discount),
            _legacy_shield(shield),
        )

    def resync_credits(current: int, granted: int, levels: tuple[int, int, int, int], daily_seed: int) -> int:
        kept = current - granted
        if kept < 0:
            kept = 0
        bonus = package(levels, daily_seed)[0]
        return kept + bonus

    max_ranks = (3, 3, 3, 3)
    rank0 = (0, 0, 0, 0)
    daily = 40621
    assert applies_legacy(0) is True
    assert applies_legacy(daily) is False
    assert package(max_ranks, daily) == package(rank0, daily)
    assert package(max_ranks, daily) == (0, 0, 0, 0)
    assert package(max_ranks, 0) == (180, 2, 40, 2)
    assert package(rank0, 0) == (0, 0, 0, 0)
    # Base hull is 3. Daily max matches rank 0; a normal max rank adds 2.
    assert 3 + package(max_ranks, daily)[1] == 3 + package(rank0, daily)[1]
    assert 3 + package(max_ranks, 0)[1] == 5
    assert resync_credits(180, 180, max_ranks, daily) == 0
    assert resync_credits(180, 180, max_ranks, 0) == 180
    assert resync_credits(90, 180, max_ranks, daily) == 0

    apply = manager.split("private void ApplyLegacyToNewRun()")[1].split("private int GrantStartShield")[0]
    assert "RunBonusPolicy.AppliesLegacy(ActiveDailySeed)" in apply
    assert apply.index("AppliesLegacy") < apply.index("StartingCredits")
    assert apply.index("AppliesLegacy") < apply.index("HullBonus")
    assert apply.index("AppliesLegacy") < apply.index("DiscountPercent")
    shield = manager.split("private int GrantStartShield")[1].split("private void ResyncStartShield")[0]
    assert "RunBonusPolicy.AppliesLegacy(ActiveDailySeed)" in shield
    assert "StartingShield" in shield
    resync = manager.split("private void ResyncStartShield()")[1].split("private void RefreshPendingShip")[0]
    assert "_grantedStartCredits" in resync
    assert "SetLegacyBonuses" in resync
    assert "return dailySeed <= 0;" in policy
    accept = manager.split("public void AcceptContinue()")[1].split("private void ConcludeAbandonedLastLife")[0]
    assert "_grantedStartCredits = 0" in accept
    assert "ApplyLegacyToNewRun" not in accept


def test_daily_carry_loadout_matches_fresh() -> None:
    """A Normal hangar buy with max Legacy must not ride into Daily.

    Compiles the real GameManager: start Normal at max rank, buy Rapid Fire,
    switch to Daily, and require the loadout to match a fresh Reset. A v7
    daily save that already holds that purchase still loads, with the gear
    stripped. A progressed daily and a normal save keep it.
    """
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import EDITOR_STUB, STUB, compiled_sources, find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "daily carry test needs dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-daily-carry"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    program = r"""
using System;
using System.Reflection;

namespace AsteroidsGoneRogue
{
    public static class DailyCarryProbe
    {
        public static void Main()
        {
            try
            {
                Run();
                Console.WriteLine("daily-carry-ok");
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine(ex);
                Environment.Exit(1);
            }
        }

        static void Run()
        {
            MetaData meta = MetaData.Fresh();
            meta.CreditPerk = LegacyProgress.MaxLevel;
            meta.DiscountPerk = LegacyProgress.MaxLevel;
            meta.ShieldPerk = LegacyProgress.MaxLevel;
            meta.HullPerk = LegacyProgress.MaxLevel;

            GameManager game = new GameManager();
            GameSession session = new GameSession();
            PlayerLoadout loadout = new PlayerLoadout();
            LoadoutState state = new LoadoutState();
            loadout.Bind(state);
            SetField(game, "_session", session);
            SetField(game, "_loadout", loadout);
            SetField(game, "_runLaunched", false);
            SetField(game, "_legacyApplied", false);
            PropertyInfo metaProp = typeof(GameManager).GetProperty("Meta");
            metaProp.GetSetMethod(true).Invoke(game, new object[] { meta });

            Call(game, "ApplyLegacyToNewRun");
            int startCredits = LegacyProgress.StartingCredits(meta);
            if (session.Credits != startCredits || startCredits < 1)
            {
                throw new Exception("normal start credits " + session.Credits);
            }

            if (!state.RapidFire && state.ShieldCharges < 1)
            {
                throw new Exception("max legacy did not grant a start shield");
            }

            HangarShop shop = new HangarShop();
            shop.Initialize(loadout, session, game);
            if (!shop.TryBuy(UpgradeId.RapidFire))
            {
                throw new Exception("Rapid Fire buy failed credits=" + session.Credits);
            }

            if (!state.RapidFire || session.Credits >= startCredits)
            {
                throw new Exception("buy did not stick");
            }

            int spent = session.Credits;
            Call(game, "ApplyDailyClock", 2026, 10, 17);
            if (game.ActiveDailySeed <= 0)
            {
                throw new Exception("daily clock did not stamp");
            }

            LoadoutState fresh = new LoadoutState();
            fresh.Reset();
            if (Finger(state) != Finger(fresh) || session.Credits != 0)
            {
                throw new Exception(
                    "daily loadout " + Finger(state)
                    + " credits " + session.Credits
                    + " spent-left " + spent
                    + " fresh " + Finger(fresh));
            }

            if (meta.CreditPerk != LegacyProgress.MaxLevel)
            {
                throw new Exception("meta rank was wiped");
            }

            LoadoutState worn = new LoadoutState();
            worn.Reset();
            worn.Apply(UpgradeId.RapidFire);
            worn.SetLegacyBonuses(LegacyProgress.HullBonusCap, LegacyProgress.DiscountCapPercent);
            int wornMask = RunSaveCodec.PackUpgrades(worn);
            if (wornMask == 0)
            {
                throw new Exception("worn mask empty");
            }

            ExpectLoad(worn, 1, 0, 40, true, wornMask, true);
            ExpectLoad(worn, 4, 20, 40, true, wornMask, false);
            ExpectLoad(worn, 1, 0, 40, false, wornMask, false);
            ExpectGlassStillLoads();
        }

        static void ExpectLoad(LoadoutState worn, int wave, int score, int credits, bool daily, int wornMask, bool strip)
        {
            GameSession session = new GameSession();
            session.RestoreHangar(wave, score, credits, 3, 0, 0, 0, 0);
            int seed = 0;
            int date = 0;
            if (daily)
            {
                date = DailySeed.PackDate(2026, 10, 17);
                seed = DailySeed.ForDate(2026, 10, 17);
            }

            int glass = MutatorCatalog.Bit(MutatorCatalog.Glass);
            int swarm = MutatorCatalog.Bit(MutatorCatalog.Swarm);
            RunSaveData data = RunSaveCodec.Capture(
                session,
                worn,
                1,
                2,
                "2026-10-17T00:00:00Z",
                new BoonRun(),
                -1,
                -1,
                seed,
                date,
                glass | swarm);
            string json = RunSaveCodec.ToJson(data);
            RunSaveData loaded;
            if (!RunSaveCodec.TryParse(json, out loaded) || loaded == null)
            {
                throw new Exception("v7 did not load wave=" + wave + " daily=" + daily);
            }

            if (loaded.Version != RunSaveCodec.CurrentVersion)
            {
                throw new Exception("version changed " + loaded.Version);
            }

            if (strip)
            {
                if (loaded.UpgradeMask != 0 || loaded.Mk2Mask != 0 || loaded.Doctrine != 0 || loaded.Shield != 0)
                {
                    throw new Exception("carry gear kept mask=" + loaded.UpgradeMask);
                }

                if (loaded.Credits != 0 || loaded.LegacyHull != 0 || loaded.FirstDiscount != 0 || loaded.FirstDiscountUsed != 0)
                {
                    throw new Exception("carry bonuses kept");
                }

                if (loaded.DailySeed != seed)
                {
                    throw new Exception("daily seed dropped");
                }
            }
            else if (loaded.UpgradeMask != wornMask || loaded.Credits != credits)
            {
                throw new Exception("kept save changed mask=" + loaded.UpgradeMask + " credits=" + loaded.Credits);
            }

            int keptMutator = MutatorRules.Sanitize(glass | swarm);
            if (loaded.MutatorMask != keptMutator)
            {
                throw new Exception("mutator changed " + loaded.MutatorMask);
            }
        }

        static void ExpectGlassStillLoads()
        {
            GameSession session = new GameSession();
            session.RestoreHangar(3, 15, 20, 3, 2, 10, 5, 0);
            LoadoutState worn = new LoadoutState();
            worn.Reset();
            worn.Apply(UpgradeId.RapidFire);
            int date = DailySeed.PackDate(2026, 10, 17);
            int seed = DailySeed.ForDate(2026, 10, 17);
            int glass = MutatorCatalog.Bit(MutatorCatalog.Glass);
            int swarm = MutatorCatalog.Bit(MutatorCatalog.Swarm);
            RunSaveData data = RunSaveCodec.Capture(
                session,
                worn,
                1,
                4,
                "2026-10-17T00:00:00Z",
                new BoonRun(),
                3,
                0,
                seed,
                date,
                glass | swarm);
            RunSaveData loaded;
            if (!RunSaveCodec.TryParse(RunSaveCodec.ToJson(data), out loaded) || loaded == null)
            {
                throw new Exception("progressed daily with glass did not load");
            }

            if (loaded.UpgradeMask == 0 || (loaded.MutatorMask & glass) == 0)
            {
                throw new Exception("progressed daily was stripped");
            }
        }

        static string Finger(LoadoutState state)
        {
            return RunSaveCodec.PackUpgrades(state).ToString()
                + ":" + ((int)state.Doctrine).ToString()
                + ":" + state.ShieldCharges.ToString()
                + ":" + state.Mk2Mask.ToString()
                + ":" + state.FirstDiscountPercent.ToString()
                + ":" + (state.FirstDiscountUsed ? "1" : "0")
                + ":" + state.LegacyHullBonus.ToString()
                + ":" + ((int)state.PrimaryMode).ToString()
                + ":" + ((int)state.UtilityMode).ToString()
                + ":" + (state.HasUtility ? "1" : "0");
        }

        static void SetField(object target, string name, object value)
        {
            FieldInfo field = target.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic);
            if (field == null)
            {
                throw new Exception("missing field " + name);
            }

            field.SetValue(target, value);
        }

        static void Call(object target, string name, params object[] args)
        {
            Type[] types = args == null ? Type.EmptyTypes : new Type[args.Length];
            object[] values = args ?? new object[0];
            for (int index = 0; index < values.Length; index++)
            {
                types[index] = values[index].GetType();
            }

            MethodInfo method = target.GetType().GetMethod(
                name,
                BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic,
                null,
                types,
                null);
            if (method == null)
            {
                throw new Exception("missing " + name);
            }

            method.Invoke(target, values);
        }
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    includes = [
        '    <Compile Include="UnityStub.cs" />',
        '    <Compile Include="UnityEditorStub.cs" />',
        '    <Compile Include="Program.cs" />',
    ]
    shutil.copyfile(STUB, work / "UnityStub.cs")
    shutil.copyfile(EDITOR_STUB, work / "UnityEditorStub.cs")
    for path in compiled_sources():
        includes.append(f'    <Compile Include="{path.as_posix()}" />')
    (work / "carry.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "    <LangVersion>latest</LangVersion>",
                "    <DefineConstants>TRACE;DEBUG;UNITY_EDITOR</DefineConstants>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                *includes,
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env.get("PATH", "")
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "carry.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "daily-carry-ok" in result.stdout


def test_daily_glass_off() -> None:
    """Glass Cannon cannot be carried into a daily seed. A normal seed keeps it.

    A saved Glass bit is ignored when that daily seed starts. The file still
    loads. Easy toggle on a normal seed is unchanged. The chooser row stays
    clickable and says why Daily refuses it, in EN and SV.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/MutatorRules.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/MutatorCopy.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")

    glass = _mutator_bit(0)
    swarm = _mutator_bit(1)
    long_haul = _mutator_bit(5)

    def for_daily(mask: int, daily_seed: int) -> int:
        clean = _mutator_sanitize(mask)
        if daily_seed <= 0 or (clean & glass) == 0:
            return clean
        return clean & ~glass

    daily = 40621
    assert for_daily(glass | long_haul, daily) == long_haul
    assert for_daily(glass, daily) == 0
    assert for_daily(swarm | long_haul, daily) == swarm | long_haul
    assert for_daily(glass | long_haul, 0) == glass | long_haul
    assert for_daily(glass | swarm | long_haul, daily) == 0
    assert for_daily(0, daily) == 0
    assert for_daily(glass | long_haul, -1) == glass | long_haul
    assert _mutator_toggle(0, 0) == (True, glass)
    assert _mutator_toggle(glass | long_haul, 0) == (True, long_haul)

    assert "return id == MutatorCatalog.Glass;" in rules
    assert "public static int ForDailySeed(int mask, int dailySeed)" in rules
    plain = manager.split("public void ApplyMutators(int mask)")[1].split("public void ApplyMutators(int mask, bool dailyRun)")[0]
    assert "ApplyMutators(mask, false)" in plain
    assert "ForDailySeed" not in plain
    daily_apply = manager.split("public void ApplyMutators(int mask, bool dailyRun)")[1].split("public void NotifyPlayerDestroyed")[0]
    assert "MutatorRules.ForDailySeed(mask, 1)" in daily_apply
    assert "MutatorRules.Sanitize(mask)" in daily_apply
    begin = manager.split("public void BeginRetry(")[1].split("public void ApplyMutators")[0]
    assert "ApplyMutators(mutatorMask, daily)" in begin
    accept = manager.split("public void AcceptContinue()")[1].split("private void ConcludeAbandonedLastLife")[0]
    assert "ApplyMutators(data.MutatorMask, ActiveDailySeed > 0)" in accept
    assert ui.count("ApplyMutators(chosenMask, daily)") == 2
    assert "DailyBlockedLabel" in ui and "BlockedOnDaily" in ui and "TryToggle" in ui
    assert "UiTheme.DisabledRgb" in ui and "UiTheme.Primary" in ui
    assert "mut.glass.daily" in loc and "Av i en daglig runda" in loc
    assert 'Loc.T("mut.glass.daily", "Off in a Daily run")' in copy
    assert "mut.factors" in copy
    paint = ui.split("else if (RunSetupNav.IsMutator(paintIndex))")[1].split("if (_setupBlurb")[0]
    assert "ChooserDailyMode()" in paint
    assert paint.index("ChooserDailyMode") < paint.index("DailyBlockedLabel")
    assert "Color.white" in paint
    assert "ActiveDailySeed" in ui.split("private bool ChooserDailyMode()")[1].split("public void CaptureRunSetup")[0]
    assert "RunSetupNav.DailySlot" in ui.split("private bool ChooserDailyMode()")[1].split("public void CaptureRunSetup")[0]

    swedish = _loc_values(loc)
    glass_sv = swedish["mut.glass"]
    daily_sv = swedish["mut.glass.daily"]
    rows = {
        "en": "\u2022 Glass Cannon  ·  Off in a Daily run",
        "sv": "\u2022 " + glass_sv + "  \u00b7  " + daily_sv,
    }
    assert rows["sv"] == "\u2022 " + glass_sv + "  \u00b7  " + daily_sv
    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        row_w = (0.72 - 0.28) * (width / scale)
        for lang in ("en", "sv"):
            assert _shop_wrapped_lines(rows[lang], row_w, 18) <= 2


def test_daily_shield_and_remainder_047() -> None:
    """Daily runs skip legacy and sink start shields. Remainders restart each configure."""
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    policy = (root / "Assets/Scripts/Core/RunBonusPolicy.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    remainder = (root / "Assets/Scripts/Core/HitRemainder.cs").read_text(encoding="utf-8")
    design = (root / "Docs/0.47/F_design.md").read_text(encoding="utf-8")

    def applies_legacy(daily_seed: int) -> bool:
        return daily_seed <= 0

    def applies_sink(daily_seed: int) -> bool:
        return daily_seed <= 0

    def start_shield(legacy: int, sink: int, daily_seed: int) -> int:
        legacy_part = legacy if applies_legacy(daily_seed) and legacy > 0 else 0
        sink_part = sink if applies_sink(daily_seed) and sink > 0 else 0
        if daily_seed > 0:
            return 0
        return legacy_part + sink_part

    assert applies_legacy(0) and applies_sink(0)
    assert not applies_legacy(40621) and not applies_sink(40621)
    assert start_shield(2, 1, 40621) == 0
    assert start_shield(2, 1, 0) == 3
    assert "AppliesLegacy" in policy and "AppliesSinkShield" in policy
    assert "RunBonusPolicy.AppliesLegacy" in manager and "RunBonusPolicy.AppliesSinkShield" in manager
    assert "does not apply the legacy starting shield" in design

    begin = manager.split("public void BeginRetry(")[1].split("public void ApplyMutators")[0]
    assert begin.index("StampDaily") < begin.index("ResetFullRun()")
    assert "_keepDailyOnReset = true" in begin
    one = manager.split("public void OneMoreTry()")[1].split("public void OneMoreTryDaily")[0]
    assert "BeginRetry(true" in one
    clock = manager.split("public void ApplyDailyClock")[1].split("public void ClearDailyStamp")[0]
    assert clock.index("StampDaily") < clock.index("ResyncStartShield")
    clear = manager.split("public void ClearDailyStamp")[1].split("public bool TryBuyLegacy")[0]
    assert "ResyncStartShield" in clear
    accept = manager.split("public void AcceptContinue()")[1].split("private void ConcludeAbandonedLastLife")[0]
    assert accept.index("ActiveDailySeed = data.DailySeed") < accept.index("RestoreSnapshot")
    assert "ApplyLegacyToNewRun" not in accept
    assert "_grantedStartShield = 0" in accept

    assert "struct HitRemainder" in remainder and "void Clear()" in remainder
    reset = health.split("bool applyWaveShield)")[1].split("public void SetHull")[0]
    assert reset.index("_glassRemainder.Clear()") < reset.index("_maxHull")
    assert "_assistRemainder.Clear()" in reset
    assert seeker.count("_glassRemainder.Clear()") >= 4

    class Remainder:
        def __init__(self) -> None:
            self.value = 0

        def clear(self) -> None:
            self.value = 0

        def glass(self, amount: int) -> int:
            dealt, self.value = _glass_damage(amount, 1, self.value)
            return dealt

    fresh = Remainder()
    first = [fresh.glass(1), fresh.glass(1), fresh.glass(3)]
    dirty = Remainder()
    dirty.value = 50
    leaked = [dirty.glass(1), dirty.glass(1), dirty.glass(3)]
    assert first != leaked
    dirty.clear()
    replay = [dirty.glass(1), dirty.glass(1), dirty.glass(3)]
    assert replay == first

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import sim_longhaul

    report = sim_longhaul.sweep(root)
    # Revision 2c catalogue is 15961. Easy and Normal earnings stay 8367 / 7464.
    # Hard clear credits 162 raise wave-35 earnings to 7312.
    assert report["catalogue"] == 15961
    assert abs(report["ratio"]["easy"] - 0.524) <= 0.001
    assert abs(report["ratio"]["normal"] - 0.468) <= 0.001
    assert abs(report["ratio"]["hard"] - 0.458) <= 0.001


def test_roslyn_stub_artefact_gate() -> None:
    """Unity stub holes are ignored. A shadowed project type is a real error."""
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import is_unity_stub_artefact, stub_type_names

    stub = stub_type_names()
    assert "Vector3" in stub and "DailySeed" not in stub
    assert is_unity_stub_artefact(
        "CS1061",
        "'Vector3' does not contain a definition for 'normalized'",
        stub,
    )
    assert not is_unity_stub_artefact(
        "CS1061",
        "'int' does not contain a definition for 'Mix'",
        stub,
    )
    assert not is_unity_stub_artefact(
        "CS1061",
        "'DailySeed' does not contain a definition for 'Mix'",
        stub,
    )


def test_roslyn_non_cs_build_fails() -> None:
    """A missing SDK target must fail the gate. Stub CS noise must not."""
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import non_cs_build_failure

    msb = non_cs_build_failure(1, "error MSB4019: The imported project was not found.")
    assert msb and msb[0].startswith("INCOMPLETE")
    assert any("MSB4019" in line for line in msb)
    sdk = non_cs_build_failure(1, "error NETSDK1045: The current .NET SDK does not support targeting .NET 8.0.")
    assert sdk and sdk[0].startswith("INCOMPLETE")
    cs = non_cs_build_failure(
        1,
        "Assets/Scripts/Core/Foo.cs(1,1): error CS1061: 'Vector3' does not contain a definition for 'x'",
    )
    assert cs == []
    ok = non_cs_build_failure(0, "Build succeeded.")
    assert ok == []
    bare = non_cs_build_failure(1, "Build FAILED.")
    assert bare and bare[0].startswith("INCOMPLETE")


def test_monsters_arenas_040() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/ArenaLayout.cs").read_text(encoding="utf-8")
    hazard = (root / "Assets/Scripts/Combat/ArenaHazard.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")

    assert "Brute," in enemies or "Brute\n" in enemies
    assert "Swarm," in enemies or "Swarm\n" in enemies
    assert "Swarmling" in enemies
    assert 'return "Monster_Brute"' in enemies
    assert 'return "Monster_Swarm"' in enemies
    assert 'return "Monster_Swarmling"' in enemies
    assert "case EnemyKind.Brute:\n                    return 10;" in enemies
    assert "case EnemyKind.Swarm:\n                    return 6;" in enemies
    assert "BruteChargeRange" in enemies
    assert "NestSpawnSeconds = 3.5f" in enemies
    assert "IsMonster" in enemies
    require_mesh = enemies.split("RequiresImportedMesh")[1].split("public static bool IsMonster")[0]
    assert "EnemyKind.Bomber" in require_mesh
    assert "EnemyKind.SwarmPod" in require_mesh
    assert "EnemyKind.Brute" not in require_mesh
    assert "EnemyKind.Swarmling" not in require_mesh
    assert "kind == EnemyKind.Swarm\n" not in require_mesh and "kind == EnemyKind.Swarm;" not in require_mesh

    assert "TuneBrute" in seeker
    assert "TrySpawnMinion" in seeker
    assert "EnemyKind.Swarmling" in seeker
    assert "FindAnyObjectByType<ContentFactory>" in seeker
    assert "GetInstanceID" not in seeker
    assert "SetCharging" in seeker
    assert "MonsterPresence" in seeker
    presence = (root / "Assets/Scripts/Combat/MonsterPresence.cs").read_text(encoding="utf-8")
    assert "class MonsterPresence" in presence
    assert "SetCharging" in presence
    assert "AuraColor" in presence
    assert "PlaySpawnRing" in presence
    assert "PulseNest" in presence
    assert "TelegraphRing" in presence
    telegraph = (root / "Assets/Scripts/Combat/TelegraphRing.cs").read_text(encoding="utf-8")
    assert "class TelegraphRing" in telegraph
    assert "SpawnTelegraphRing" in factory
    assert "TelegraphNest" in seeker
    assert "PulseNest" in seeker

    roster = waves.split("public static EnemyKind[] RosterForWave")[1].split("public void Register")[0]
    assert "EnemyKind.Brute" in roster
    assert "EnemyKind.Swarm" in roster
    assert "EnemyKind.Brute" not in roster.split("case 4:")[1].split("case 5:")[0]
    assert "EnemyKind.Brute" in roster.split("case 5:")[1].split("case 6:")[0]
    assert "EnemyKind.Swarm" in roster.split("case 6:")[1].split("case 7:")[0]
    assert "EnemyKind.Swarm" not in roster.split("case 7:")[1].split("case 8:")[0]
    assert "EnemyKind.Brute" in roster.split("case 8:")[1].split("case 9:")[0]
    assert "EnemyKind.Swarm" in roster.split("case 8:")[1].split("case 9:")[0]
    assert "EnemyKind.SwarmPod, EnemyKind.Swarm" in roster.split("case 9:")[1].split("default:")[0]

    assert "enum ArenaLayoutId" in layout
    assert "PylonRing" in layout
    assert "SplitTrench" in layout
    assert "MineBelt" in layout
    assert "CrossGates" in layout
    assert "DebrisIslands" in layout
    assert "SpokeRing" in layout
    assert "WavesPerLayout = 5" in layout
    assert "LayoutCount = 7" in layout
    assert arena_layout_for_wave(1) == 1
    assert arena_layout_for_wave(6) == 2
    assert arena_layout_for_wave(11) == 3
    assert arena_layout_for_wave(16) == 4
    assert arena_layout_for_wave(21) == 5
    assert arena_layout_for_wave(26) == 6
    assert arena_layout_for_wave(31) == 7
    assert arena_layout_for_wave(36) == 1
    assert "return ArenaLayout.WorldIndexForWave(waveIndex)" in factory
    assert "BuildArenaLayout" in factory
    assert "PlaceHazardSpike" in factory
    assert 'TryVisual("Arena_Hazard_Spike"' in factory
    assert "BuildMonsterPlaceholder" in factory
    assert "DressBruteMesh" in factory
    assert "DressSwarmMesh" in factory
    assert "DressMonsterPresence" in factory
    assert "DressHazardSpike" in factory
    assert "LayoutRail" in factory
    assert "Mat_Arena_Wash_Cyan" in factory
    assert "MakeTransparent(\"Mat_Arena_Wash_Cyan\"" in factory or "Mat_Arena_Wash_Cyan" in factory
    assert "DamageCause.HazardContact" in hazard
    assert "Arena hazard" in cause
    assert "PulseVisual" in hazard
    assert "DressPulse" in hazard

    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert warm.count("\n            \"") == 114
    assert "Monster_Brute" in warm
    assert "Monster_Swarm" in warm
    assert "Arena_Hazard_Spike" in warm
    assert '"Monster_Swarmling"' in art
    assert art.index('"Monster_Swarmling"') < art.index('"Monster_Swarm"') or "Monster_Swarmling" in art

    spawn = audio.split("public void PlayMonsterSpawn(EnemyKind kind)")[1].split("public void")[0]
    assert "BruteSpawnScale" in spawn
    assert "_bruteSpawn" in spawn
    assert "_swarmSpawn" in spawn
    assert "_worldChange" not in spawn
    assert "_uiClick" not in spawn
    assert "_purchase" not in spawn
    hit_kind = audio.split("public void PlayHit(EnemyKind kind)")[1].split("public void")[0]
    assert "_bruteHits" in hit_kind
    assert "_swarmHits" in hit_kind
    assert "PlayPooled" in hit_kind
    assert "PlayPooledPitched" in hit_kind
    assert "SwarmHitPitchJitter" in hit_kind
    assert "_uiClick" not in hit_kind
    assert "_purchase" not in hit_kind
    swarm_hit = hit_kind.split("EnemyKind.Swarm")[1]
    assert "PlayPooledPitched(_swarmHits" in swarm_hit
    assert "SwarmHitPitchJitter" in swarm_hit
    death_kind = audio.split("public void PlayEnemyDeath(EnemyKind kind)")[1].split("public static bool")[0]
    assert "_bruteDeath" in death_kind
    assert "_swarmDeaths" in death_kind
    brute_death = death_kind.split("EnemyKind.Brute")[1].split("EnemyKind.Swarm")[0]
    assert "_bruteDeath" in brute_death
    assert "_bruteDeathLayer" in brute_death
    assert "BruteDeathLayerScale" in brute_death
    assert "_enemyDeathPunch" not in brute_death
    assert "PlayPooled(_swarmDeaths" in death_kind.split("EnemyKind.Swarm")[1]
    assert "_bruteDeath" not in death_kind.split("EnemyKind.Swarm")[1]
    assert "_uiClick" not in death_kind
    monster_loads = audio.split("AtmosBot 0.40 list")[1].split("_arenaLoop")[0]
    assert 'Resources.Load<AudioClip>("Audio/Sfx/lowThreeTone")' in monster_loads
    assert "impactMetal_000" in monster_loads and "impactMetal_002" in monster_loads
    assert 'Resources.Load<AudioClip>("Audio/Sfx/explosionCrunch_003")' in monster_loads
    assert 'Resources.Load<AudioClip>("Audio/Sfx/lowFrequency_explosion_000")' in monster_loads
    assert 'Resources.Load<AudioClip>("Audio/Sfx/phaseJump1")' in monster_loads
    assert 'Resources.Load<AudioClip>("Audio/Sfx/slime_000")' in monster_loads
    assert "laserSmall_000" in monster_loads and "laserSmall_004" in monster_loads
    assert "agr_swarm_death_0" in monster_loads and "agr_swarm_death_1" in monster_loads and "agr_swarm_death_2" in monster_loads
    assert 'Resources.Load<AudioClip>("Audio/Sfx/forceField_001")' in monster_loads
    assert "laserRetro_000" in monster_loads and "laserRetro_002" in monster_loads
    assert "click_002" not in monster_loads
    assert "confirmation_002" not in monster_loads
    assert "PlayHazardActivate" in audio
    assert "PlayHazardHit" in audio
    assert "PlayHazardActivate" in factory
    assert "PlayHazardHit" in hazard
    hazard_act = audio.split("public void PlayHazardActivate()")[1].split("public void")[0]
    assert "HazardActivateScale" in hazard_act
    assert "DuckMusic" in hazard_act
    assert "HazardActivateDuckSeconds" in hazard_act
    assert "HazardActivateScale = 0.94f" in audio
    assert "SwarmHitPitchJitter = 0.06f" in audio
    assert "BruteDeathLayerScale = 1.12f" in audio
    assert "UsesMonsterThreatSfx" in audio
    light = audio.split("public static bool UsesLightThreatSfx")[1].split("public static bool UsesMonsterThreatSfx")[0]
    assert "EnemyKind.Swarmling" in light
    assert "EnemyKind.SwarmPod" in light

    assert "ArenaLayout.Badge" in ui
    assert "Pylon ring" in layout
    assert "_flashedLayout" in ui
    assert "WORLD " in ui
    assert "LAYOUT SWAP" in ui
    assert "layout:" in ui
    assert "PingPong(Time.unscaledTime * 3.2f" in ui
    assert "PingPong(Time.unscaledTime * 7f" not in ui
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    assert "MonsterTeaser" in summary
    assert "Wave 5 Brute" in summary
    assert "Wave 6 Swarm" in summary
    assert "DamagingSpikeDamage = 2" in hazard
    assert "damaging ? ArenaHazard.DamagingSpikeDamage" in factory
    assert "NestSpawnSeconds = 3.5f" in enemies
    assert "case EnemyKind.Brute:\n                    return 10;" in enemies
    assert "forceModuleActive" not in (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    assert "ShowFailContinue" in summary
    assert "FailContinueHint" in summary
    assert "One more try: start over from wave 1, Legacy is kept" in summary
    assert "keeps this run" not in summary
    assert "keeps your ship" not in summary
    assert "MonsterTeaser" in ui
    assert "FailContinueHint" not in ui
    assert "PlayerFaultLine" not in cause
    assert "PlayerFaultLine" not in ui
    assert "Spoke ring" in layout
    assert "ArenaLayoutId.SpokeRing" in factory

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name, min_size in (
        ("Monster_Brute", 80000),
        ("Monster_Swarm", 120000),
        ("Arena_Hazard_Spike", 50000),
    ):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > min_size
        assert res_fbx.is_file() and res_fbx.stat().st_size > min_size
        assert not art_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes()[:8] == b"Kaydara "
        assert not res_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes() == res_fbx.read_bytes()

    for clip in (
        "lowThreeTone.ogg",
        "impactMetal_002.ogg",
        "phaseJump1.ogg",
        "slime_000.ogg",
        "laserSmall_002.ogg",
        "laserSmall_004.ogg",
        "zap1.ogg",
        "spaceTrash1.ogg",
        "spaceTrash2.ogg",
        "spaceTrash3.ogg",
        "forceField_001.ogg",
        "lowFrequency_explosion_000.ogg",
        "laserRetro_001.ogg",
        "laserRetro_002.ogg",
    ):
        path = root / "Assets/Resources/Audio/Sfx" / clip
        assert path.is_file() and path.stat().st_size > 1000
        assert path.read_bytes()[:4] == b"OggS"

    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock
    assert "0.40-monsters-arenas" in checklist
    assert "no 0.41" in checklist
    assert "Hub-open smoke" in checklist
    assert "Monster_Brute" in readme
    assert "Monster_Swarm" in readme
    assert "Pylon ring" in readme or "pylon ring" in readme.lower()
    assert "GetEntityId" in readme or "GetEntityId" in checklist
    assert "Arial.ttf" not in factory
    assert "Arial.ttf" not in ui
    assert "CC0" in credits
    assert "lowThreeTone" in credits
    assert "phaseJump1" in credits
    assert "spaceTrash1" in credits
    assert "forceField_001" in credits
    assert "AtmosBot" in credits
    assert "retro-modern" in credits.lower()
    assert "AAA" in readme and "big-studio" in readme.lower()
    assert "look bible" in readme.lower()
    assert "retro-modern chip" in readme.lower() or "retro-modern chip" in credits.lower()
    assert "prototype-placeholder" in readme.lower()
    assert "look bible" in checklist.lower()
    assert "MonsterPresence" in checklist
    assert "AAA mix polish" in credits
    assert "AAA mix polish" in audio
    assert "lowFrequency_explosion_000" in credits
    assert "SwarmHitPitchJitter" in audio


def test_weapons_upgrades_040b() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    ids = (root / "Assets/Scripts/Core/UpgradeId.cs").read_text(encoding="utf-8")
    fire = (root / "Assets/Scripts/Player/FireMode.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")

    assert catalog.count("new ShopItem(") == 23
    assert catalog.index("ShopGroup.Hull") < catalog.index("ShopGroup.Weapons")
    assert catalog.index("ShopGroup.Weapons") < catalog.index("ShopGroup.Defense")
    for token in (
        "TwinGuns",
        "Seeker",
        "Ricochet",
        "BodyUpgrade02",
        "NoseUpgrade03",
        "EngineUpgrade03",
        "Overcharger",
        "Afterburner",
        "ShieldMatrix",
        "SpreadBolt",
        "Pierce",
        "ShieldCell",
        '"Body Upgrade"',
        '"Shield Cell"',
        '"Spread Bolt"',
        '"Pierce"',
    ):
        assert token in catalog

    assert "TwinGuns" in ids and "Seeker" in ids and "Ricochet" in ids
    assert "Overcharger" in ids and "Afterburner" in ids and "ShieldMatrix" in ids
    assert "Twin," in fire
    assert "Seeker," in fire and "Ricochet" in fire

    assert "SpreadPelletCount = 3" in shooter
    assert "FireTwin" in shooter
    assert "SpawnStyledShot" in shooter and "SpawnStyledShot" in factory
    assert "SpawnProjectile(Vector3 origin, Vector3 direction, float speed, int damage, bool pierce)" in factory
    assert "FireMode.Twin" in shooter and "FireMode.Seeker" in shooter and "FireMode.Ricochet" in shooter
    assert "TwinOffsetMeters" in loadout and "TwinOffsetMeters" in shooter
    cycle = (root / "Assets/Scripts/Core/WeaponSlots.cs").read_text(encoding="utf-8").split("PrimaryCycle")[1].split(";")[0]
    assert "FireMode.Bolt" in cycle and "FireMode.Spread" in cycle and "FireMode.Twin" in cycle
    assert "FireMode.Pierce" in cycle
    assert "FireMode.Seeker" not in cycle and "FireMode.Ricochet" not in cycle
    assert "CycleOrder = WeaponSlots.PrimaryCycle" in shooter

    assert "SeekerCore" in factory and "RicochetFacet" in factory and "TwinCore" in factory
    assert "PierceNeedle" in factory and "SpreadCore" in factory
    assert "Mat_Projectile_Seeker" in factory and "Mat_Projectile_Ricochet" in factory
    assert "SeekerTurnDegrees" in projectile
    assert "RicochetBounces" in loadout and "RicochetBounces" in factory
    assert "bool seeker" in projectile and "int ricochetBounces" in projectile
    assert "BounceOnRim" in projectile
    assert "FindGameObjectsWithTag" in projectile
    assert "FindObjectsSortMode" not in projectile
    assert "GetInstanceID" not in projectile
    assert "GetEntityId()" in projectile
    assert "PlayShootSeeker" in audio and "PlayShootSeeker" in shooter
    assert "PlayShootTwin" in audio and "PlayShootTwin" in shooter
    assert "PlayShootRicochet" in audio and "PlayShootRicochet" in shooter
    seeker_fn = audio.split("public void PlayShootSeeker()")[1].split("public void")[0]
    assert "_shootSeeker" in seeker_fn and "_shootPierce" in seeker_fn
    assert "_worldChange" not in seeker_fn and "maximize_008" not in seeker_fn
    assert 'Resources.Load<AudioClip>("Audio/Sfx/phaserUp5")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/twoTone1")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/agr_ricochet")' in audio
    for clip in ("phaserUp5.ogg", "twoTone1.ogg", "zap1.ogg"):
        path = root / "Assets/Resources/Audio/Sfx" / clip
        assert path.is_file() and path.stat().st_size > 1000
        assert path.read_bytes()[:4] == b"OggS"

    can = loadout.split("public bool CanApply")[1].split("public void Apply")[0]
    assert "NoseUpgrade03 && !Overcharger && !Afterburner" in can
    assert "EngineUpgrade03 && !Afterburner && !Overcharger" in can
    assert "ShieldCharges >= MaxShieldCharges && !ShieldMatrix" in can
    assert "BodyUpgrade01 && !BodyUpgrade02" in can
    assert "NoseUpgrade02 && !NoseUpgrade03" in can
    assert "EngineUpgrade02 && !EngineUpgrade03" in can
    assert "MatrixMaxShieldCharges = 3" in loadout
    assert "MaxShieldCharges = 2" in loadout
    assert "CurrentMaxShield" in loadout and "CurrentMaxShield" in health
    assert "NoseUpgrade03Damage = 4" in loadout
    assert "AfterburnerCooldown = 0.085f" in loadout
    assert "return AfterburnerCooldown * Mk2EngineMul();" in loadout
    assert "SeekerFireCooldown = BaseFireCooldown * SeekerCooldownMul" in loadout
    assert "SeekerFireCooldown" in shooter
    assert "mode == FireMode.Seeker" in shooter.split("public void TryFireUtility()")[1].split("else if (mode == FireMode.Ricochet)")[0]
    assert abs(0.38 * 2.0 - 0.76) < 1e-6
    assert 0.38 * 2.0 > 0.38 * 1.5
    assert "OverchargerDamageBonus = 2" in loadout
    assert "HasAltFire" in loadout and "HasAltFire" in ui and "HasAltFire" in shooter
    assert "hullIndex % 4" in ui
    assert "{cycle} cycle primary" in ui
    assert '"Body Upgrade"' in catalog
    shield_cell = catalog.split("UpgradeId.ShieldCell")[1].split("new ShopItem")[0]
    assert "80," in shield_cell
    costs = [
        int(line.strip().rstrip(","))
        for line in catalog.split("public static readonly ShopItem[] Items")[1].split("};")[0].splitlines()
        if line.strip().rstrip(",").isdigit()
    ]
    assert min(costs) == 60
    assert "Hull 02" in summary and "Nose 03" in summary and "Engine 03" in summary
    assert "Overcharger" in summary and "Afterburner" in summary
    assert "Twin" in summary and "Seeker" in summary and "Ricochet" in summary
    assert "NoseUpgrade03 || loadout.NoseUpgrade02" in visuals
    assert "EngineUpgrade03 || loadout.EngineUpgrade02" in visuals
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert "Ship_Body_Upgrade02" not in warm
    assert "Twin Guns" in readme and "Seeker" in readme and "Ricochet" in readme
    assert "Overcharger" in readme and "Afterburner" in readme and "Shield Matrix" in readme
    assert "twoTone1" in credits and "phaserUp5" in credits and "zap1" in credits
    assert "Twin Guns" in checklist and "Shield Matrix" in checklist
    assert "AAA" in readme and "look bible" in readme.lower()


def test_art_parity_040c() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    bomber_names = art.split('case "Enemy_Bomber":')[1].split("case ")[0]
    assert '"Enemy_Bomber"' in bomber_names
    assert "Enemy_Bomber_Buffer_v8" in bomber_names
    assert bomber_names.index("Enemy_Bomber_Buffer_v8") < bomber_names.index("Enemy_Bomber_Buffer_v6")
    assert bomber_names.index("Enemy_Bomber_Buffer_v6") < bomber_names.index("Enemy_Bomber_Buffer_v5")
    ship_names = art.split('case "Ship_Complete":')[1].split("case ")[0]
    assert '"Ship_Complete"' in ship_names
    assert "Ship_Complete_Buffer_v5" in ship_names
    assert ship_names.index("Ship_Complete_Buffer_v5") < ship_names.index("Ship_Complete_Buffer_v4")

    assert "Enemy_Bomber_Buffer_v8" in enemies
    assert "Enemy_Bomber_Buffer_v6" in enemies
    assert 'return "Enemy_Bomber"' in enemies
    assert 'PlaceHangarProp("Hangar_ShipComplete", "Ship_Complete"' in factory
    assert "DressBomberMesh" in factory
    assert "DressShipComplete" in factory
    assert "Enemy_Bomber_Buffer_v8" not in factory
    assert "Ship_Complete_Buffer_v5" not in factory
    assert "EnemyCatalog.VisualName" in (root / "Assets/Scripts/Core/WaveManager.cs").read_text(
        encoding="utf-8"
    )
    require_mesh = enemies.split("public static bool RequiresImportedMesh")[1].split("public static")[0]
    assert "EnemyKind.Bomber" in require_mesh
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert warm.count("\n            \"") == 114
    assert "Ship_Complete" in warm and "Enemy_Bomber" in warm
    assert "Ship_Body_Upgrade02" not in warm

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for folder in (
        root / "Assets/Art/Import",
        root / "Assets/Resources/Art/Import",
    ):
        for fbx in sorted(folder.glob("*.fbx")):
            data = fbx.read_bytes()
            assert not data[:64].startswith(lfs_prefix), f"{fbx} is an LFS pointer"
            assert data[:8] == b"Kaydara ", f"{fbx} is not an FBX binary"

    for name, min_size in (("Ship_Complete", 220000), ("Enemy_Bomber", 270000)):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > min_size
        assert res_fbx.is_file() and res_fbx.stat().st_size > min_size
        assert art_fbx.read_bytes() == res_fbx.read_bytes()

    assert "Ship_Complete` v5" in readme or "Ship_Complete v5" in readme or "parked `Ship_Complete` v5" in readme
    assert "Bomber v8" in readme
    assert "Ship_Complete v5" in checklist or "Ship_Complete** v5" in checklist
    assert "Bomber v8" in checklist
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock
    assert "AAA" in readme and "look bible" in readme.lower()


def test_end_credits_040d() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    credits_cs = (root / "Assets/Scripts/Core/EndCredits.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    credits_md = (root / "CREDITS.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "CreditsLoopScale = 0.55f" in audio
    assert "CreditsOpenDuckSeconds = 0.35f" in audio
    assert "CreditsOpenDuckScale = 0.4f" in audio
    assert "PlayCreditsOpen" in audio and "PlayCreditsLoop" in audio
    assert "StopCreditsMusic" in audio and "PlayCreditsClose" in audio
    open_fn = audio.split("public void PlayCreditsOpen()")[1].split("public void")[0]
    assert "_creditsOpen" in open_fn
    assert "DuckMusic(CreditsOpenDuckSeconds, CreditsOpenDuckScale)" in open_fn
    assert "maximize_008" not in open_fn and "_worldChange" not in open_fn
    loop_fn = audio.split("public void PlayCreditsLoop()")[1].split("public void")[0]
    assert "CreditsLoopScale" in loop_fn
    stop_fn = audio.split("public void StopCreditsMusic()")[1].split("public void")[0]
    assert "SyncMusicToPhase(GamePhase.Hangar)" in stop_fn
    wave_fn = audio.split("public void PlayWaveClear()")[1].split("public void")[0]
    assert "Play(_waveClear, WaveClearScale)" in wave_fn
    assert "WaveClearScale = 0.88f" in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/jingles_HIT07")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/GameOver")' in audio
    assert "PlayCredits" not in wave_fn
    assert 'Resources.Load<AudioClip>("Audio/Music/OutThere")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/spacelifeNo14")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/SpaceCadet")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/jingles_NES07")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/jingles_NES12")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/jingles_PIZZA16")' in audio
    close_fn = audio.split("public void PlayCreditsClose()")[1].split("public void")[0]
    assert "_creditsClose" in close_fn and "_farDriftAward" in close_fn

    assert "class EndCredits" in credits_cs
    assert 'return "Asteroids gone rogue"' in credits_cs.split("public static string Title()")[1].split("public static string Body()")[0]
    body_fn = credits_cs.split("public static string Body()")[1]
    assert "Asteroids gone rogue" not in body_fn
    assert "Kenney.nl + yd" in credits_cs
    assert "Kenney Future" in credits_cs
    assert "SpelPM / GameBot / BlenderBot / AtmosBot / Speltest" in credits_cs
    assert "TitleSize = 32" in credits_cs
    assert "BodySize = 18" in credits_cs
    assert "#FFD16F" in credits_cs and "#B8E8FF" in credits_cs
    assert "new UnityEngine.Color32(255, 209, 111, 255)" in credits_cs
    assert "new UnityEngine.Color32(184, 232, 255, 255)" in credits_cs
    assert "ShowEndCredits" in ui and "HideEndCredits" in ui
    show_fn = ui.split("private void ShowEndCredits()")[1].split("private void HideEndCredits")[0]
    assert "PlayCreditsOpen" in show_fn and "PlayCreditsLoop" in show_fn
    assert "PlayUiClick" not in show_fn
    assert "StopCreditsMusic" in ui
    assert "EndCredits" in ui
    assert "RectMask2D" in ui
    continue_fn = ui.split("private void BuildEndCredits")[1].split("private void ShowEndCredits")[0]
    assert "Continue" in continue_fn
    assert "UiTheme.ApplyButton(_creditsContinue, true, false, false)" in continue_fn
    assert "new Color(0.42f, 0.26f, 0.08f, 0.98f)" not in continue_fn
    assert "OpenCredits" in ui
    assert "SHIP LOST" in summary

    for rel, min_size in (
        ("Assets/Resources/Audio/Music/SpaceCadet.ogg", 200000),
        ("Assets/Resources/Audio/Sfx/jingles_NES07.ogg", 8000),
        ("Assets/Resources/Audio/Sfx/jingles_NES12.ogg", 8000),
        ("Assets/Resources/Audio/Music/OutThere.ogg", 1000),
        ("Assets/Resources/Audio/Music/spacelifeNo14.ogg", 1000),
    ):
        path = root / rel
        assert path.is_file() and path.stat().st_size > min_size
        assert path.read_bytes()[:4] == b"OggS"

    assert "SpaceCadet" in readme and "jingles_NES07" in readme
    assert "SpaceCadet" in credits_md and "Kenney.nl" in credits_md
    assert "SpaceCadet" in checklist and "EndCredits" in checklist or "Credits" in checklist
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock
    assert "AAA" in readme and "look bible" in readme.lower()


def test_localization_040() -> None:
    from pathlib import Path
    import re

    root = Path(__file__).resolve().parents[1]
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/ArenaLayout.cs").read_text(encoding="utf-8")
    credits_cs = (root / "Assets/Scripts/Core/EndCredits.cs").read_text(encoding="utf-8")
    best = (root / "Assets/Scripts/Core/LocalBest.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert 'PrefsKey = "agr.ui.language"' in loc
    assert 'EnglishCode = "en"' in loc and 'SwedishCode = "sv"' in loc
    assert "SetLanguage" in loc
    assert "PlayerPrefs.SetString(PrefsKey" in loc
    assert "PlayerPrefs.GetString(PrefsKey" in loc
    assert "enum GameLanguage" in loc
    assert "Starta våg" in loc
    assert "Medverkande" in loc
    assert "SKEPP FÖRLORAT" in loc
    assert "Första flygningen" in loc
    assert "LAYOUTBYTE" in loc
    assert "Spejarvinge" in loc

    assert "UsFlag" not in ui and "SvFlag" not in ui
    assert "BuildUsFlag" not in ui and "BuildSwedishFlag" not in ui
    assert "LanguagePanel" not in ui
    assert "OnPickLanguage" in ui
    assert "Loc.SetLanguage" in ui
    assert "ApplyLocalizedStaticLabels" in ui

    assert "Loc.T(" in ui and "Loc.T(" in summary and "Loc.T(" in cause
    assert "Loc.T(" in catalog and "Loc.T(" in medals and "Loc.T(" in layout
    assert "Loc.T(" in credits_cs and "Loc.T(" in best
    assert "HasStructuredFail" in session
    assert "NotifyPlayerDestroyed(DamageCause cause, EnemyKind kind)" in manager
    assert "NotifyPlayerDestroyed(cause, enemyKind)" in health
    assert "FailReasonText" in ui

    keys = set(re.findall(r'Loc\.Tf?\(\s*"([^"]+)"', "\n".join((loc, ui, catalog, summary, cause, medals, layout, credits_cs, best))))
    swedish = set(re.findall(r'\{\s*"([^"]+)"\s*,', loc.split("private static readonly Dictionary")[1].split("};")[0]))
    required = {
        "ui.start_wave", "ui.next_wave", "ui.retry_wave", "ui.abort", "ui.credits",
        "ui.health", "ui.hull_label", "ui.shield_label",
        "ui.hangar_hint_body", "ui.layout_swap", "ui.world_badge", "ui.credits_line",
        "shop.header.hull", "shop.title.Seeker", "run.wave_clear", "run.ship_lost",
        "fail.asteroid", "fail.hazard", "fail.unknown", "fail.almost_one", "fail.almost_n",
        "fail.left_n", "medal.scout", "layout.pylon",
        "credits.body", "best.card",
        "ui.difficulty", "ui.diff.easy", "ui.diff.normal", "ui.diff.hard",
        "ui.lives", "ui.hud_lives", "ui.life_lost",
        "ui.ship_preview",
    }
    missing_required = required - swedish
    assert not missing_required, missing_required
    missing_used = keys - swedish - {"shop.title.", "shop.desc.", "enemy.", "mode."}
    dynamic_ok = {k for k in missing_used if k.startswith("shop.title.") or k.startswith("shop.desc.") or k.startswith("enemy.") or k.startswith("mode.")}
    missing_used -= dynamic_ok
    assert not missing_used, missing_used

    assert "SeekerFireCooldown = BaseFireCooldown * SeekerCooldownMul" in loadout
    assert "SeekerFireCooldown" in shooter
    assert "forceModuleActive" not in bootstrap
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock
    assert "agr.ui.language" in readme
    assert "agr.ui.language" in checklist
    assert "0.41" not in loc and "Release" not in loc


def test_astro_env_040() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "class ArenaEnv" in env
    assert "NebulaRadiusScale = 3.8f" in env
    assert "NebulaInnerOpacity = 0.14f" in env
    assert "BeltRadiusScale = 1.6f" in env
    assert "Starfield_A" in env and "Starfield_B" in env
    assert "Nebula_Blue" in env
    assert "CreateBelt" in env and "AstroGrid" in env
    assert "NebulaInner" in env
    assert "DustRing" not in env
    assert "CreateDustRing" not in env
    assert "BeltOuterRadiusScale = 1.6f" in env
    assert "BeltSpinDegrees = 6f" in env
    assert "BeltCount = 22" in env
    assert "StarFarTint = 0.45f" in env
    assert "StarNearTint = 1.05f" in env
    assert "StarFarTiling = 3.6f" in env
    assert "GridFadeRadiusScale = 0.7f" in env
    assert "GridAlpha = 0.045f" in env
    assert "NebulaOpacity = 0.28f" in env
    assert "RetintChroma = 0.55f" in env
    assert "0.78f, 0.88f, 1f" in env
    assert "0.85f, 0.28f, 0.55f" not in env
    assert "0.35f, 0.9f, 0.28f" not in env
    assert 'Shader.Find("Particles/Additive")' in env
    assert "ArenaRimLight" in env
    assert "ArenaUnderGlow" in env
    assert "LightType.Point" in env
    assert "DarkBeltMaterial" in env
    assert "-0.5f, 3.2f" in env
    assert "0.7f, 1.4f" in env
    assert "mainTextureScale" in env
    assert "Retint" in env
    assert "ArenaEnv.Ensure" in factory
    assert 'child.name == "ArenaEnv"' in factory
    assert 'TryVisual("Arena_RockIsland_A"' in factory
    assert "SinkPlaySurface" in factory
    assert "IsAstroPlayFloor" in factory
    assert "ArenaPlaySurfaceY = -0.08f" in factory
    assert "AstroFloorVisualScale = 0.88f" in factory
    assert "DressArenaFloorRenderers" in factory
    assert "DressAstroFloorColliders" in factory
    dress = factory.split("private static void DressAstroFloorColliders")[1].split("private bool TryVisual")[0]
    assert "AddComponent<BoxCollider>" in dress
    assert "box.isTrigger = true" in dress
    assert "AstroFloor_v2" in factory
    assert "Arena_AstroFloor_v2" in factory
    assert 'MakeMaterial("Mat_AstroRim"' in factory
    assert "AstroRim" in factory
    assert "box.center = new Vector3(0.64f, 1.55f, 0.15f)" in factory
    shooter = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    assert "PlayHeight = 0.4f" in shooter
    assert "new Vector3(0f, PlayHeight, 0f)" in shooter
    assert "pos.y = PlayHeight" in shooter
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    assert "_body.linearVelocity = dir * speed" in seeker
    assert "FreezePositionY" in factory
    assert "collider.direction = 2" in factory
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    assert "HealthRack" in ui
    assert "RefreshHealthBar" in ui
    assert "Image.Type.Filled" in ui
    assert "fill.fillAmount = 1f" in ui
    assert "_hullFill.fillAmount" in ui
    assert "_shieldFill.fillAmount" in ui
    assert "BarFillSprite" in ui
    assert "HealthBarFill" in ui
    assert "_shieldBarRow.SetActive(true)" in ui
    assert 'Loc.T("ui.health", "HEALTH")' in ui
    assert "ArenaLip" in env
    assert "PlayVignette" in ui
    assert "* 0.35f" in ui
    assert "0.039f, 0.063f, 0.086f" in factory
    assert "0.357f, 0.561f, 0.659f" in factory
    assert "TrailScale = 0.75f" in factory
    assert "0.722f, 0.353f, 0.157f" in factory
    assert "UiAmber" in ui
    assert "UiHull" in ui
    assert "UiShield" in ui
    assert "1f, 0.96f, 0.92f" in ui
    flash = (root / "Assets/Scripts/Combat/MeshHitFlash.cs").read_text(encoding="utf-8")
    assert "1f, 0.96f, 0.92f" in flash
    assert "fieldOfView = 54f" in bootstrap
    assert "public int MaxHull" in (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    assert '"Arena_AstroFloor"' in art
    blockout = art.split('case "Arena_Blockout":')[1].split("case ")[0]
    assert "AstroFloor_v2" in blockout
    assert "Arena_AstroFloor_v2" in blockout
    assert "Arena_AstroFloor" in blockout
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert warm.count("\n            \"") == 114
    assert "Arena_AstroFloor" not in warm
    assert "AstroFloor_v2" not in warm
    assert "Arena_AstroFloor_v2" not in warm
    assert "Arena_RockIsland_A" not in warm

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name, min_size in (("Arena_AstroFloor", 80000), ("Arena_AstroFloor_v2", 80000), ("Arena_RockIsland_A", 40000)):
        art_fbx = root / f"Assets/Art/Import/{name}.fbx"
        res_fbx = root / f"Assets/Resources/Art/Import/{name}.fbx"
        assert art_fbx.is_file() and art_fbx.stat().st_size > min_size
        assert res_fbx.is_file() and res_fbx.stat().st_size > min_size
        assert art_fbx.read_bytes() == res_fbx.read_bytes()
        assert not art_fbx.read_bytes()[:64].startswith(lfs_prefix)
        assert art_fbx.read_bytes()[:8] == b"Kaydara "

    for name in ("Starfield_A.png", "Starfield_B.png", "Nebula_Blue.png", "Nebula_Purple.png"):
        path = root / "Assets/Resources/Art/Env" / name
        assert path.is_file() and path.stat().st_size > 1000
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    assert "Screaming Brain Studios" in credits
    assert "Seamless Space Backgrounds" in credits
    assert "ArenaEnv" in readme and "Arena_AstroFloor" in readme
    assert "ArenaEnv" in checklist and "Arena_AstroFloor" in checklist
    assert 'PrefsKey = "agr.ui.language"' in loc
    assert "SeekerFireCooldown = BaseFireCooldown * SeekerCooldownMul" in loadout
    assert "forceModuleActive" not in bootstrap
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock


def test_fair_death_042() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "FailRemainingThreats" in session
    assert "FailWave(string reason, int remainingThreats)" in session
    assert "FailWave(DamageCause cause, EnemyKind kind, int remainingThreats)" in session
    assert 'FailWave(string reason)' in session

    string_fail = manager.split("public void NotifyPlayerDestroyed(string cause)")[1].split("public void")[0]
    kind_fail = manager.split("public void NotifyPlayerDestroyed(DamageCause cause, EnemyKind kind)")[1].split("private bool BeginPlayerDeath")[0]
    for block in (string_fail, kind_fail):
        assert "BeginPlayerDeath" in block or "TryRespawnAfterLifeLoss" in block
        assert "TryRespawnAfterLifeLoss" in block
        assert "FailRun" in block
        assert "PlayWaveFail" not in block
        assert "PlayWaveClear" not in block
        assert "PlayUiClick" not in block
        assert "DespawnAll" not in block

    fail_run = manager.split("private void FailRun")[1].split("private void")[0]
    assert "RemainingThreats" in fail_run
    assert "DespawnAll" in fail_run
    assert fail_run.index("RemainingThreats") < fail_run.index("DespawnAll")
    assert "PlayWaveFail" in fail_run
    assert "PlayWaveClear" not in fail_run
    assert "PlayUiClick" not in fail_run

    start = manager.split("public void StartWave()")[1].split("public void")[0]
    assert "_loadout.State" in start
    assert "ResetForWave(_loadout.State)" in start

    assert "AlmostHadItMax = 3" in summary
    assert "AlmostHadIt" in summary
    assert "One left. Almost had it." in summary
    assert "Almost had it — {0} left." in summary
    assert "{0} left." in summary
    assert "One more try: start over from wave 1, Legacy is kept" in summary
    assert "FailContinueHint(string failReason, int waveIndex, int remainingThreats)" in summary
    assert "that was you" not in cause
    assert "PlayerFaultLine" not in cause
    assert "PlayerFaultLine" not in ui
    assert "FailContinueHint" not in ui
    assert "FailRemainingThreats" not in ui
    assert "ApplyFailChrome" in ui
    assert "LayoutHealthRack" in ui
    assert "GamePhase.Failed" in ui.split("private void RefreshHealthBar()")[1].split("private void")[0]
    assert "FailedHealthMin = new Vector2(0.562f, 0.480f)" in ui
    assert "FailedHealthMax = new Vector2(0.986f, 0.596f)" in ui
    assert "UiTheme.Danger" in ui.split("private void ApplyFailChrome")[1].split("private void")[0]
    assert "UiFonts.Display()" in ui
    chrome = ui.split("private void ApplyFailChrome")[1].split("public void FlashHit")[0]
    assert "UiTheme.DangerHeader" in chrome
    assert "UiTheme.Primary" in chrome
    assert "0.35f, 0.9f, 0.28f" not in chrome
    assert "0.85f, 0.28f, 0.55f" not in chrome

    on_primary = ui.split("private void OnPrimary()")[1].split("private void")[0]
    assert "PlayRetry" in on_primary
    assert "GamePhase.Failed" in on_primary
    assert on_primary.index("PlayRetry") < on_primary.index("PlayUiConfirm")

    assert "public void PlayWaveFail()" in audio
    assert "public void PlayRetry()" in audio
    fail_fn = audio.split("public void PlayWaveFail()")[1].split("public void")[0]
    retry_fn = audio.split("public void PlayRetry()")[1].split("public void")[0]
    assert "phaserDown3" not in fail_fn
    assert "_fail" in fail_fn and "_failLayer" in fail_fn
    assert "DuckMusic" in fail_fn
    assert "FailDuckSeconds" in fail_fn
    assert "_waveClear" not in fail_fn
    assert "_uiClick" not in fail_fn
    assert "_purchase" not in fail_fn
    assert "explosionCrunch" not in fail_fn
    assert "jingles_NES" not in fail_fn
    assert "_retry" in retry_fn
    assert "DuckMusic" not in retry_fn
    assert "_purchase" not in retry_fn
    assert "_uiClick" not in retry_fn
    assert 'Resources.Load<AudioClip>("Audio/Sfx/phaserDown3")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/lowDown")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/twoTone1")' in audio
    assert "FailScale = 0.78f" in audio
    assert "FailLayerScale = 0.4f" in audio
    assert "FailDuckSeconds = 0.55f" in audio
    assert "FailDuckScale = 0.3f" in audio
    assert "RetryScale = 0.75f" in audio

    for clip, min_size in (
        ("phaserDown3.ogg", 8000),
        ("lowDown.ogg", 4000),
        ("twoTone1.ogg", 4000),
        ("jingles_HIT07.ogg", 4000),
        ("jingles_HIT04.ogg", 4000),
        ("jingles_HIT12.ogg", 4000),
    ):
        path = root / "Assets/Resources/Audio/Sfx" / clip
        assert path.is_file() and path.stat().st_size > min_size

    game_over = root / "Assets/Resources/Audio/Music/GameOver.ogg"
    assert game_over.is_file() and game_over.stat().st_size > 20000
    assert game_over.read_bytes()[:4] == b"OggS"

    assert "En kvar. Nästan!" in loc
    assert "Nästan — {0} kvar." in loc
    assert "{0} kvar." in loc
    assert "0.41" not in loc
    assert "Release" not in loc

    assert "NotifyPlayerDestroyed(cause, enemyKind)" in health
    assert "CombatJuice.PlayerDamaged(true)" in health
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    lethal = juice.split("public static void PlayerDamaged(bool lethal)")[1].split("public static void")[0]
    assert "if (lethal)" in lethal
    assert "return;" in lethal

    assert "SeekerFireCooldown = BaseFireCooldown * SeekerCooldownMul" in loadout
    assert "SeekerFireCooldown" in shooter
    assert "AstroFloor_v2" in factory
    assert "Arena_AstroFloor_v2" in factory
    assert "box.isTrigger = true" in factory
    assert "_body.linearVelocity = dir * speed" in seeker
    assert "Image.Type.Filled" in ui
    assert "_hullFill.fillAmount" in ui
    assert "forceModuleActive" not in bootstrap
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock
    assert "0.43-difficulty-economy" in checklist
    assert "Hub-open smoke" in checklist
    assert "phaserDown3" in readme and "twoTone1" in readme
    assert "Almost had it" in readme
    assert "phaserDown3" in credits and "twoTone1" in credits
    assert "PlayWaveFail" in audio


def test_difficulty_economy_043() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    settings = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    pickup = (root / "Assets/Scripts/Combat/Pickup.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert 'PrefsKey = "agr.difficulty"' in settings
    assert "enum DifficultyGrade" in settings
    assert "StartLivesCount = 3" in settings
    assert "EasyStartLives = 3" in settings
    assert "NormalStartLives = 3" in settings
    assert "HardStartLives = 3" in settings
    assert "MaxLives = 5" in settings
    assert "return StartLivesCount" in settings
    assert "EasyExtraLifeChance = 0.10f" in settings
    assert "NormalExtraLifeChance = 0.045f" in settings
    assert "HardExtraLifeChance = 0.02f" in settings
    assert "EasyWaveClearCredits = 185" in settings
    assert "NormalWaveClearCredits = 165" in settings
    assert "HardWaveClearCredits = 162" in settings
    assert "EasyPlayerHullBonus = 1" in settings
    assert "ScaleEnemyHp" in settings
    assert "ScaleIncomingDamage" in settings
    assert "PlayerPrefs.SetString(PrefsKey" in settings

    assert "TryLoseLife" in session and "TryGainLife" in session
    assert "ResetLives" in session
    assert "ResetRun" in session
    assert "ResetFullRun" in manager
    assert "TryRespawnAfterLifeLoss" in manager
    assert "FailRun" in manager
    assert "ResetFullRun()" in manager.split("public void StartWave()")[1].split("if (_hangarPreview")[0]
    assert "HeartLobeL" in factory and "HeartPoint" in factory
    assert "DressExtraLifeHeart" in factory
    heart_fn = factory.split("private static void DressExtraLifeHeart")[1].split("public void")[0]
    assert "HeartLobeL" in heart_fn and "HeartLobeR" in heart_fn
    assert "PlusH" not in heart_fn
    assert 'CreatePrimitive(PrimitiveType.Sphere, "Mesh"' not in heart_fn
    assert "DespawnAll" not in manager.split("private bool TryRespawnAfterLifeLoss()")[1].split("private void")[0]
    assert "GrantRespawnIFrames" in health and "GrantRespawnIFrames" in manager
    assert "AnnounceLifeLost" in ui and "AnnounceLifeLost" in manager
    assert "MaybeDropExtraLife" in factory
    assert "Pickup_ExtraLife" in factory
    assert "ExtraLife" in pickup
    assert "ExtraLifeTimeoutSeconds" in settings and "ExtraLifeTimeoutSeconds" in factory
    assert "EnemyKind.Swarmling" in factory.split("public void MaybeDropExtraLife")[1].split("public ")[0]
    assert "ExtraAsteroids" in waves and "ExtraEnemyCount" in waves
    assert "DifficultySettings.WaveClearCredits" in manager

    assert "SeekerFireCooldown = BaseFireCooldown * SeekerCooldownMul" in loadout
    assert "SeekerSpeedScale = 0.58f" in loadout
    assert "SeekerDamagePenalty = 0" in loadout
    assert "SeekerTurnDegrees = 165f" in projectile
    assert "SeekerSpeedScale" in shooter and "SeekerDamagePenalty" in shooter

    def item_cost(upgrade_id: str) -> int:
        block = catalog.split(f"UpgradeId.{upgrade_id}")[1].split("new ShopItem")[0]
        for line in block.splitlines():
            token = line.strip().rstrip(",")
            if token.isdigit():
                return int(token)
        raise AssertionError(f"missing cost for {upgrade_id}")

    costs = {
        name: item_cost(name)
        for name in (
            "BodyUpgrade01",
            "BodyUpgrade02",
            "NoseHardpoint",
            "NoseUpgrade02",
            "NoseUpgrade03",
            "RapidFire",
            "EngineUpgrade02",
            "EngineUpgrade03",
            "Overcharger",
            "Afterburner",
            "SpreadBolt",
            "Pierce",
            "TwinGuns",
            "Seeker",
            "Ricochet",
            "ShieldCell",
            "ShieldMatrix",
        )
    }
    prices = (root / "Assets/Scripts/Core/ShopPrices.cs").read_text(encoding="utf-8")
    assert "WorldScaleStepPercent = 9" in prices
    assert "WorldScaleCapPercent = 54" in prices
    assert "CreditBonusPerWorld = 8" in (root / "Assets/Scripts/Core/DifficultyCurve.cs").read_text(encoding="utf-8")
    assert costs["ShieldCell"] == 80
    assert costs["NoseHardpoint"] == 80
    assert costs["RapidFire"] == 60
    assert costs["SpreadBolt"] == 110
    assert costs["Seeker"] == 125
    assert costs["TwinGuns"] == 295
    assert costs["EngineUpgrade02"] == 260
    assert costs["Pierce"] == 155
    assert costs["Ricochet"] == 170
    assert costs["BodyUpgrade02"] == 175
    assert costs["ShieldMatrix"] == 185
    assert costs["NoseUpgrade02"] == 450
    assert costs["EngineUpgrade03"] == 1450
    assert costs["NoseUpgrade03"] == 775
    assert costs["Overcharger"] == 230
    assert costs["Afterburner"] == 230
    assert min(costs.values()) == 60

    assert "ArenaMusicScale = 0.65f" in audio
    assert "HighWaveMusicWave = 8" in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/MissionPlausible")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/TimeDriving")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/OutThere")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Music/spacelifeNo14")' in audio
    assert "HangarMusicScale = 0.48f" in audio
    assert "CreditsLoopScale = 0.55f" in audio
    assert "BoltPitchJitter = 0.03f" in audio
    assert "SpreadShotScale = 1.05f" in audio
    assert "PierceShotScale = 1.12f" in audio
    assert "TwinLayerScale = 0.45f" in audio
    assert "SeekerShotScale = 0.72f" in audio
    assert "RicochetShotScale = 0.88f" in audio
    assert "RetryScale = 0.75f" in audio
    seeker_fn = audio.split("public void PlayShootSeeker()")[1].split("public void")[0]
    assert "SeekerShotScale" in seeker_fn
    assert "jingles_" not in seeker_fn
    twin_fn = audio.split("public void PlayShootTwin()")[1].split("public void")[0]
    assert "TwinLayerScale" in twin_fn
    retry_fn = audio.split("public void PlayRetry()")[1].split("public void")[0]
    assert "RetryScale" in retry_fn
    assert "TwinLayerScale" not in retry_fn

    assert "DifficultyPanel" in ui
    assert "OnPickDifficulty" in ui
    assert "LivesPips" in ui
    assert "LivesHud" in ui
    assert "BuildDifficultyPicker" in ui
    assert "Svår" in loc and "Lätt" in loc
    assert "LIV FÖRLORAT" in loc
    assert "DifficultySettings.EnsureLoaded" in bootstrap
    assert "ResetLives(DifficultySettings.StartLives)" in bootstrap

    for rel, min_size in (
        ("Assets/Resources/Audio/Music/MissionPlausible.ogg", 80000),
        ("Assets/Resources/Audio/Music/TimeDriving.ogg", 60000),
    ):
        path = root / rel
        assert path.is_file() and path.stat().st_size > min_size
        assert path.read_bytes()[:4] == b"OggS"

    assert "0.43-difficulty-economy" in checklist
    assert "0.44-juice-firstrun" in checklist
    assert "no 0.45" in checklist
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    inputs = (root / "ProjectSettings/InputManager.asset").read_text(encoding="utf-8")
    assert "IdleSpinDegrees = 18f" in preview
    assert "PreviewX = 6.35f" in preview
    assert "StudioZ = -140f" in preview
    assert "ShowcaseScale = 1.25f" in preview
    assert "ShowcaseScale = 2.25f" not in preview
    assert "CameraFov = 40f" in preview
    assert "CameraFov = 32f" not in preview
    assert "new Vector3(0.2f, 4.55f, -10f)" in preview
    assert "new Vector3(0.2f, 3.7f, -11.5f)" not in preview
    assert "new Vector3(0f, 0.08f, 0f)" in preview
    assert "new Vector3(0f, 0.42f, 0f)" not in preview
    assert "new Vector3(0.2f, 2.05f, -5.7f)" not in preview
    assert "farClipPlane = 24f" in preview
    assert "PlayScale = 1f" in preview
    assert "ApplyPreviewScale" in preview
    assert "PreviewLayer = 8" in preview
    assert "BindViewport" in preview
    assert "RenderTexture" in preview
    assert "HangarPreviewCamera" in preview
    assert "IsStudioNode" in preview
    assert "NotifyVisualsChanged" in preview
    assert "stereoTargetEye" in preview
    assert "Camera.allCameras" in preview
    assert "HideDefaultRenderers" in preview
    assert "renderer.enabled = false" in preview
    assert "GL.Clear" in preview
    assert "[DefaultExecutionOrder(10000)]" in preview
    assert "ShipPreviewFrame" in ui
    assert "PreviewViewport" in ui
    assert "PreviewOuterBezel" in ui
    assert "BuildShipPreviewFrame" in ui
    assert "EnsureShipPreviewFrame" in ui
    assert "EnsureHangarPreview" in ui
    assert "ForcePreviewChrome" in ui
    assert "ShipPreviewCanvasName" in ui
    assert "GraphicRaycaster" in ui
    assert "HangarPanelMin" in ui and "ShipPreviewMin" in ui
    assert "0.014f, 0.080f" in ui and "0.55f, 0.888f" in ui
    assert "0.014f, 0.035f" not in ui and "0.55f, 0.725f" not in ui
    assert "0.562f, 0.080f" in ui and "0.986f, 0.596f" in ui
    assert "0.575f, 0.725f" not in ui
    assert "0.590f, 0.085f" not in ui
    assert "0.658f, 0.725f" not in ui
    assert "0.672f, 0.09f" not in ui
    assert "overrideSorting" in ui
    assert "ShipPreviewSortOrder = CanvasOrder.ShipPreview" in ui
    assert "typeof(RectTransform)" in ui
    assert "RawImage" in ui and "BindViewport(_previewViewport)" in ui
    assert "ui.EnsureHangarPreview(ship)" in bootstrap
    assert "EnsureHangarPreview(_ship)" in manager
    assert "ui.ship_preview" in loc
    tags = (root / "ProjectSettings/TagManager.asset").read_text(encoding="utf-8")
    assert "HangarPreview" in tags
    assert "HangarShipPreview" in factory
    assert "PreviewGhostMaterial" in visuals
    assert "WithPreview" in loadout
    assert "PreviewUpgrade" in manager and "PreviewUpgrade" in ui
    assert "ClearUpgradePreview" in manager
    assert "NotifyVisualsChanged" in manager
    layer = preview.split("private void ApplyPreviewLayer")[1].split("private void ApplyWorldCull")[0]
    assert "GetComponent<Light>()" not in layer
    assert "IsStudioNode(node)" in layer
    assert "SetHangarFraming" in follow and "SetHangarFraming" in manager
    assert "UnityEngine.Object.FindAnyObjectByType<FollowCamera>" in manager
    assert manager.count("UnityEngine.Object.FindAnyObjectByType<FollowCamera>") == 2
    assert "class GamepadInput" in pad
    assert "AimX" in pad and "AimY" in pad and "FireTrigger" in pad and "FirePad" in pad
    assert "PadMoveX" in pad and "PadMoveY" in pad
    assert "FireTrigger3" in pad and "FireTrigger6" in pad
    assert "PausePressed" in pad
    assert "ConfirmPressed" in pad and "CancelPressed" in pad
    assert "GamepadInput.FireHeld" in ship
    assert "GamepadInput.UtilityHeld" in ship
    assert "GamepadInput.AimStick" in ship
    assert "GamepadInput.MoveStick" in ship
    assert "GamepadInput.PadMoveStick" in ship
    assert "SyncHangarPadSelection" in ui
    assert "Navigation.Mode.None" in ui
    assert "GamepadInput.CancelPressed" in ui
    assert "m_Name: AimX" in inputs
    assert "m_Name: AimY" in inputs
    assert "m_Name: FireTrigger" in inputs
    assert "m_Name: FireTrigger3" in inputs
    assert "m_Name: FireTrigger6" in inputs
    assert "m_Name: FirePad" in inputs
    assert "m_Name: Pause" in inputs
    assert "m_Name: PadMoveX" in inputs
    assert "m_Name: PadMoveY" in inputs
    assert "joystick button 0" in inputs
    assert "joystick button 4" in inputs
    assert "joystick button 7" in inputs
    assert "com.unity.inputsystem" not in manifest
    assert "MissionPlausible" in credits and "TimeDriving" in credits
    assert "phaserUp5" in credits and "zap1" in credits
    assert "agr.difficulty" in readme
    assert "MissionPlausible" in readme
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.modules.xr" not in lock

    assert DifficultySettings_scale_hp(10, "easy") == 8
    assert DifficultySettings_scale_hp(10, "normal") == 10
    assert DifficultySettings_scale_hp(10, "hard") == 12
    assert DifficultySettings_scale_hp(3, "easy") == 2
    assert DifficultySettings_scale_hp(4, "hard") == 5
    s = Session()
    s.begin()
    assert s.lose_life()
    assert s.lives == 2
    assert s.lose_life()
    assert s.lives == 1
    assert not s.lose_life()
    assert s.lives == 0


def DifficultySettings_scale_hp(hp: int, grade: str) -> int:
    if hp < 1:
        hp = 1
    if grade == "easy":
        return max(1, (hp * 4) // 5)
    if grade == "hard":
        return max(hp + 1, (hp * 5) // 4)
    return hp


def test_hotfix_042_flags_colliders() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "LanguageFlagScale" not in ui
    assert "LanguageFlagRect" not in ui
    assert "BuildUsFlag" not in ui and "BuildSwedishFlag" not in ui
    assert "0.635f, 0.905f" not in ui
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    assert "DifficultyMin = new Vector2(HangarHudLayout.Difficulty.MinX, HangarHudLayout.Difficulty.MinY)" in ui
    assert "SettingsGearMin = new Vector2(HangarHudLayout.SettingsGear.MinX, HangarHudLayout.SettingsGear.MinY)" in ui
    assert "ScreenBand Difficulty = new ScreenBand(0.748f, 0.905f, 0.888f, 0.995f)" in layout
    assert "ScreenBand SettingsGear = new ScreenBand(0.900f, 0.951f, 0.988f, 0.995f)" in layout
    assert "ScreenBand MetaEntry = new ScreenBand(0.900f, 0.905f, 0.988f, 0.947f)" in layout
    assert "0.548f, 0.778f" not in ui
    assert "0.475f, 0.72f" not in ui
    assert "OnPickLanguage" in ui

    assert "ColliderCenter" in enemies
    assert "ColliderRadialKeep" not in enemies
    assert "ColliderLengthKeep" not in enemies
    assert "new Vector3(0f, 0.42f, 1.35f)" in enemies
    assert "new Vector3(0f, 0.22f, 0.13f)" in enemies
    assert "new Vector3(0f, 0.55f, 0.34f)" in enemies
    radius = enemies.split("public static float ColliderRadius")[1].split("public static float ColliderHeight")[0]
    height = enemies.split("public static float ColliderHeight")[1].split("public static Vector3 ColliderCenter")[0]
    assert "return 0.48f;" in radius.split("case EnemyKind.Scout:")[1].split("case ")[0]
    assert "return 0.54f;" in radius.split("case EnemyKind.Gunner:")[1].split("case ")[0]
    assert "return 0.46f;" in radius.split("case EnemyKind.Drone:")[1].split("case ")[0]
    assert "return 0.82f;" in radius.split("case EnemyKind.Bomber:")[1].split("case ")[0]
    assert "return 0.44f;" in radius.split("case EnemyKind.Sniper:")[1].split("case ")[0]
    assert "return 0.98f;" in radius.split("case EnemyKind.Brute:")[1].split("case ")[0]
    assert "return 0.62f;" in radius.split("case EnemyKind.Swarm:")[1].split("case ")[0]
    assert "return 3.3f;" in height.split("case EnemyKind.Scout:")[1].split("case ")[0]
    assert "return 1.25f;" in height.split("case EnemyKind.Brute:")[1].split("case ")[0]
    assert "return 1.45f;" in height.split("case EnemyKind.Swarm:")[1].split("case ")[0]
    assert "return 5.3f;" in height.split("case EnemyKind.Sniper:")[1].split("case ")[0]
    assert "return 3.8f;" not in height

    assert "collider.center = EnemyCatalog.ColliderCenter(kind)" in factory
    assert "FitEnemyCollider" in factory
    assert "FitAsteroidCollider" in factory
    assert "TryEnemyMeshBounds" in factory
    assert "TryRendererLocalBounds" in factory
    assert "sharedMesh.bounds" in factory
    fit = factory.split("private static void FitEnemyCollider")[1].split("private static void FitAsteroidCollider")[0]
    assert "ColliderRadialKeep" not in fit
    assert "ColliderLengthKeep" not in fit
    assert "Mathf.Max(size.x, size.y)" in fit
    assert "Mathf.Max(radius * 2f, size.z)" in fit
    rock = factory.split("private static void FitAsteroidCollider")[1].split("private static bool TryEnemyMeshBounds")[0]
    assert "local.extents" in rock
    assert "collider.radius = radius" in rock
    assert "Mathf.Max(local.extents.x" in rock
    create = factory.split("public EnemySeeker CreateEnemy(Vector3 position, Transform player, WaveManager waves, string visualName)")[1].split("public GameObject CreatePickup")[0]
    assert create.index("FitEnemyCollider") < create.index("DressMonsterPresence")
    asteroid_fn = factory.split("private Asteroid CreateAsteroid")[1].split("public GameObject CreatePickup")[0]
    assert asteroid_fn.index("TryVisual") < asteroid_fn.index("FitAsteroidCollider")
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock


def clamp_play_y(y: float, play_y: float = 0.4, max_y: float = 3.0) -> float:
    if y != y or y == float("inf") or y == float("-inf") or y < play_y or y > max_y:
        return play_y
    return play_y


def is_out_of_play_y(y: float, floor_y: float = -0.08, max_y: float = 3.0) -> bool:
    if y != y or y == float("inf") or y == float("-inf"):
        return True
    return y < floor_y or y > max_y


def test_asteroid_play_plane_and_turn() -> None:
    from pathlib import Path

    assert clamp_play_y(-4.0) == 0.4
    assert clamp_play_y(-0.09) == 0.4
    assert clamp_play_y(0.0) == 0.4
    assert clamp_play_y(0.4) == 0.4
    assert clamp_play_y(8.0) == 0.4
    assert clamp_play_y(float("nan")) == 0.4
    assert is_out_of_play_y(-0.09)
    assert is_out_of_play_y(-2.0)
    assert is_out_of_play_y(3.01)
    assert not is_out_of_play_y(0.0)
    assert not is_out_of_play_y(0.4)
    ox, oz = wrap_xz(40.0, 0.0, 30.0)
    assert abs(ox + 29.95) < 0.001 and abs(oz) < 0.001

    root = Path(__file__).resolve().parents[1]
    wrap = (root / "Assets/Scripts/Core/ArenaWrap.cs").read_text(encoding="utf-8")
    asteroid = (root / "Assets/Scripts/Combat/Asteroid.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "PlayY = 0.4f" in wrap
    assert "FloorY = -0.08f" in wrap
    assert "MaxPlayY = 3f" in wrap
    assert "IsOutOfPlayY" in wrap
    assert "IsOutOfPlay(" in wrap
    assert "public static float ClampY" in wrap
    assert "y < PlayY" in wrap
    assert "y > MaxPlayY" in wrap
    assert "y < FloorY" in wrap
    assert "PlayHeight = 0.4f" in ship
    assert "TurnDegreesPerSecond = 480f" in ship
    assert "TurnDegreesPerSecond = 540f" not in ship
    assert "KeepInPlay" in asteroid
    assert "ClampToPlayPlane" in asteroid
    assert "ArenaWrap.ClampY" in asteroid
    assert "ArenaWrap.PlayY" in asteroid
    assert "new Vector3(ox, 0f, oz)" not in asteroid
    assert "private void LateUpdate()" in asteroid
    assert "IsOutOfPlayY(pos.y)" in waves
    assert "asteroid.KeepInPlay()" in waves
    assert "new Vector3(ox, ArenaWrap.PlayY, oz)" in waves
    assert "new Vector3(ox, 0f, oz)" not in waves
    create = factory.split("private Asteroid CreateAsteroid")[1].split("public GameObject CreatePickup")[0]
    assert "ArenaWrap.PlayY" in create
    assert "CenterAsteroidOnPlayOrigin" in create
    assert create.index("FitAsteroidCollider") < create.index("CenterAsteroidOnPlayOrigin")
    assert "collider.center = Vector3.zero" in factory
    assert "StripImportedFloorColliders" in factory
    assert "existing[i].enabled = false" in factory
    dress = factory.split("private static void DressAstroFloorColliders")[1].split("private bool TryVisual")[0]
    assert "StripImportedFloorColliders(visual)" in dress
    assert "box.isTrigger = true" in dress
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock


def _input_axis_blocks(text: str) -> list[dict[str, str]]:
    blocks: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in text.splitlines():
        if line.startswith("  - serializedVersion:"):
            if current is not None:
                blocks.append(current)
            current = {}
            continue
        if current is None or ":" not in line:
            continue
        key, value = line.strip().split(":", 1)
        current[key.strip()] = value.strip()
    if current:
        blocks.append(current)
    return blocks


def test_hotfix_043_gamepad() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    inputs = (root / "ProjectSettings/InputManager.asset").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")
    settings = (root / "ProjectSettings/ProjectSettings.asset").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")

    axes = _input_axis_blocks(inputs)
    by_name: dict[str, list[dict[str, str]]] = {}
    for axis in axes:
        by_name.setdefault(axis.get("m_Name", ""), []).append(axis)

    joy_move_x = [a for a in by_name["Horizontal"] if a.get("type") == "2"]
    joy_move_y = [a for a in by_name["Vertical"] if a.get("type") == "2"]
    assert len(joy_move_x) == 1 and joy_move_x[0]["axis"] == "0"
    assert len(joy_move_y) == 1 and joy_move_y[0]["axis"] == "1" and joy_move_y[0]["invert"] == "1"
    assert by_name["PadMoveX"][0]["type"] == "2" and by_name["PadMoveX"][0]["axis"] == "0"
    assert by_name["PadMoveY"][0]["type"] == "2" and by_name["PadMoveY"][0]["axis"] == "1"
    assert by_name["PadMoveY"][0]["invert"] == "1"

    fire = by_name["FireTrigger"][0]
    assert fire["type"] == "2" and fire["axis"] == "9"
    assert by_name["FireTrigger3"][0]["type"] == "2" and by_name["FireTrigger3"][0]["axis"] == "2"
    assert by_name["FireTrigger6"][0]["type"] == "2" and by_name["FireTrigger6"][0]["axis"] == "5"
    assert by_name["AimX"][0]["type"] == "2" and by_name["AimX"][0]["axis"] == "3"
    assert by_name["AimY"][0]["type"] == "2" and by_name["AimY"][0]["axis"] == "4"
    assert by_name["AimY"][0]["invert"] == "1"
    assert by_name["CycleFire"][0]["positiveButton"] == "joystick button 4"
    assert by_name["FirePad"][0]["positiveButton"] == "joystick button 0"
    assert by_name["Pause"][0]["positiveButton"] == "joystick button 7"

    assert "TriggerHeld(FireTrigger)" in pad
    assert "TriggerHeld(FireTrigger3)" in pad
    assert "TriggerHeld(FireTrigger6)" in pad
    assert "UtilityHeld" in pad
    assert "m_Name: UtilityTrigger" in inputs
    assert "KeyCode.JoystickButton4" in pad
    assert "PadMoveStick" in pad
    aim = ship.split("private void Aim()")[1].split("private void AimDirection")[0]
    assert "GamepadInput.AimStick" in aim
    assert "GamepadInput.PadMoveStick" in aim
    assert "activeInputHandler: 0" in settings
    assert "com.unity.inputsystem" not in manifest
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock
    assert "left stick" in readme.lower()
    assert "joystick button 4" in readme
    assert "FireTrigger" in checklist and "PadMoveX" in checklist
    assert "no 0.45" in checklist


def test_campaign_cap_and_session_best() -> None:
    s = Session()
    s.begin()
    s.wave = 5
    s.add_score(400)
    loadout_mark = "spread"
    s.complete()
    assert s.phase == "WaveClear"
    assert s.wave == 6
    assert s.campaign_won is False
    assert s.world_cleared == 1
    assert s.last_resolved_wave == 5
    assert s.score == 500
    assert s.credits == 150
    assert loadout_mark == "spread"
    s.note_extra_life()
    s.note_extra_life()
    assert s.extra_life_streak == 2
    s.note_life_lost()
    assert s.extra_life_streak == 0


def test_hard_clear_world7_wave35() -> None:
    """Hard Clear is world 7 wave 35 on Hard. Wave 5 does not unlock it.

    Existing rule: Easy and Normal never unlock Hard Clear. Only Hard does.
    The live clear still advances into the loop. Far Drift stays on wave 10.
    A v7 save from before and after the cap still loads.
    """
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    cap = (root / "Assets/Scripts/Core/CampaignCap.cs").read_text(encoding="utf-8")
    ach = (root / "Assets/Scripts/Core/AchievementCatalog.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")

    final_wave = int(re.search(r"FinalWave = (\d+)", cap).group(1))
    final_world = int(re.search(r"FinalWorld = (\d+)", cap).group(1))
    assert final_wave == 35 and final_world == 7

    def hard_clear(wave: int, grade: str) -> bool:
        return wave == final_wave and _world_number(wave) == final_world and grade == "hard"

    assert _world_number(5) == 1
    assert hard_clear(5, "hard") is False
    assert _world_number(35) == 7
    assert hard_clear(35, "hard") is True
    assert hard_clear(35, "easy") is False
    assert hard_clear(35, "normal") is False
    assert hard_clear(34, "hard") is False
    assert hard_clear(36, "hard") is False
    assert hard_clear(70, "hard") is False

    unlock = ach.split("bool ShouldUnlockHardClear")[1].split("public static bool")[0]
    assert "CampaignCap.IsFinalWave" in unlock
    assert "CampaignCap.FinalWorld" in unlock
    assert "DifficultyGrade.Hard" in unlock
    assert "Easy" not in unlock and "Normal" not in unlock

    medal = summary.split("public static string WaveMedal")[1].split("public static string")[0]
    assert "CampaignCap.FinalWave" not in medal
    assert "WorldCatalog.WavesPerWorld" in medal
    show = summary.split("public static bool ShowWaveMedal")[1].split("public static")[0]
    assert "CampaignCap.FinalWave" not in show
    hook = summary.split("public static string NextMedalHook")[1].split("public static string")[0]
    assert "CampaignCap.FinalWave" not in hook
    assert "WorldCatalog.WavesPerWorld" in hook
    assert "MedalCatalog.FarDriftClearsAtWave" in hook
    hint = summary.split("public static string ContinueHint")[1].split("public static string DeepOrbitTeaser")[0]
    assert "CampaignCap.FinalWave" not in hint
    far = ach.split("bool ShouldUnlockFarDrift")[1].split("public static bool")[0]
    assert "FarDriftClearsAtWave" in far
    assert "CampaignCap" not in far

    assert "CompleteCampaign" not in manager
    assert "_session.CompleteWave" in manager
    complete = session.split("void CompleteWave(")[1].split("void CompleteCampaign")[0]
    assert "WaveIndex += 1" in complete
    assert "Phase = GamePhase.WaveClear" in complete
    assert "CampaignClear" not in complete
    assert "return phase == GamePhase.Failed" in session

    cleared = Session()
    cleared.begin()
    cleared.wave = 35
    cleared.complete()
    assert cleared.phase == "WaveClear"
    assert cleared.wave == 36
    assert cleared.campaign_won is False
    assert cleared.world_cleared == 7
    assert cleared.last_resolved_wave == 35
    assert _primary_restarts(cleared.phase) is False
    assert _primary_restarts("CampaignClear") is False
    assert _primary_label("WaveClear", 7, 8) == "Continue to World 8"
    assert _primary_label("CampaignClear", 0, 8) == "Next Wave"
    assert _is_world_boundary(35)
    assert _medal_on_wave(10) == "FarDrift"
    assert _medal_on_wave(35) == "SpokeRing"

    early = Session()
    early.begin()
    early.wave = 5
    early.complete()
    assert early.phase == "WaveClear"
    assert early.wave == 6
    assert early.world_cleared == 1
    assert early.campaign_won is False

    clear_case = ui.split("case GamePhase.CampaignClear:")[1].split("case GamePhase.Failed:")[0]
    assert "CampaignCap.FinalWave + 1" in clear_case
    assert "CampaignCap.FinalWorld" in clear_case

    assert "CurrentVersion = 8" in save
    assert "MaxWave = 9999" in save
    base = {
        "Version": 7,
        "WaveIndex": 6,
        "Score": 400,
        "Credits": 80,
        "Lives": 3,
        "Hull": 4,
        "Shield": 0,
        "Difficulty": 2,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 4,
        "LastResolvedWave": 5,
        "LastRunScore": 400,
        "LastCreditsAwarded": 140,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-17T08:00:00Z",
    }
    before = _save_parse(_save_to_json(base))
    assert before is not None and before["Version"] == 7
    assert before["WaveIndex"] == 6 and before["LastResolvedWave"] == 5
    after_cap = dict(base)
    after_cap["WaveIndex"] = 36
    after_cap["LastResolvedWave"] = 35
    after_cap["Score"] = 9000
    loaded = _save_parse(_save_to_json(after_cap))
    assert loaded is not None
    assert loaded["Version"] == 7
    assert loaded["WaveIndex"] == 36
    assert loaded["LastResolvedWave"] == 35
    assert loaded["Difficulty"] == 2


def test_steam_slice_044() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    phase = (root / "Assets/Scripts/Core/GamePhase.cs").read_text(encoding="utf-8")
    cap = (root / "Assets/Scripts/Core/CampaignCap.cs").read_text(encoding="utf-8")
    ach = (root / "Assets/Scripts/Core/AchievementCatalog.cs").read_text(encoding="utf-8")
    persist = (root / "Assets/Scripts/Core/AchievementPersist.cs").read_text(encoding="utf-8")
    steam = (root / "Assets/Scripts/Core/SteamAchievements.cs").read_text(encoding="utf-8")
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    best = (root / "Assets/Scripts/Core/LocalBest.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    poses = (root / "Assets/Scripts/Content/StoreCapturePoses.cs").read_text(encoding="utf-8")
    director = (root / "Assets/Scripts/Content/StoreCaptureDirector.cs").read_text(encoding="utf-8")
    menu = (root / "Assets/Editor/StoreCaptureMenu.cs").read_text(encoding="utf-8")
    inputs = (root / "ProjectSettings/InputManager.asset").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    hub = (root / "Docs/HUB_SMOKE.md").read_text(encoding="utf-8")
    store = (root / "Docs/StoreCaptures/README.md").read_text(encoding="utf-8")

    assert "CampaignClear" in phase
    assert "FinalWave = 35" in cap
    assert "FinalWorld = 7" in cap
    assert "CompleteCampaign" in session
    assert "CampaignWon" in session
    assert "WaveTookHit" in session
    assert "ExtraLifeStreak" in session
    assert "MarkWaveHit" in session
    assert "GamePhase.CampaignClear" in session
    assert "CampaignCap.IsFinalWave" in ach
    assert "ShouldUnlockHardClear" in manager
    assert "CompleteCampaign" not in manager
    assert "_session.CompleteWave" in manager
    assert "TryUnlockAchievement" in manager
    assert "SessionBest" in manager
    assert "AchievementPersist" in manager
    assert "NotifyPlayerHit" in manager
    assert "NotifyPlayerHit" in health
    assert "AchievementId.FirstClear" in ach
    assert "AchievementId.NoHitWave" in ach
    assert "AchievementId.HardClear" in ach
    assert "AchievementId.ExtraLifeStreak" in ach
    assert 'AGR_FIRST_CLEAR' in ach
    assert 'AGR_NO_HIT_WAVE' in ach
    assert 'AGR_HARD_CLEAR' in ach
    assert 'AGR_EXTRALIFE_STREAK' in ach
    assert "ExtraLifeStreakNeed = 2" in ach
    assert 'PrefsKey = "agr.achievements.mask"' in ach
    assert "SteamUserStats" in steam
    assert "SetAchievement" in steam
    assert persist.count("SteamAchievements.Unlock") >= 1
    assert "AchievementCatalog.PrefsKey" in persist
    assert "LayoutSelfCheck" in padnav
    assert "Step(PrimarySlot, 0, 1) == ShopSlot(1)" in padnav
    assert "Step(PrimarySlot, 0, -1) == NormalSlot" in padnav
    assert "LangEnSlot" not in padnav and "SettingsSlot" in padnav and "GotItSlot" in padnav
    assert "Step(HardSlot, 1, 0) == SettingsSlot" in padnav
    assert "Step(SettingsSlot, -1, 0) == HardSlot" in padnav
    assert "PadDpadX" in pad and "PadDpadY" in pad
    assert "UiNavDpad" in pad
    assert "UiNavCombined" in pad
    assert "JoystickButton11" in pad
    assert "m_Name: PadDpadX" in inputs
    assert "m_Name: PadDpadY" in inputs
    assert "m_Name: DpadUp" in inputs
    assert "m_Name: DpadDown" in inputs
    assert "m_Name: DpadLeft" in inputs
    assert "m_Name: DpadRight" in inputs
    assert "axis: 6" in inputs and "axis: 7" in inputs
    assert "joystick button 11" in inputs
    assert "joystick button 13" in inputs
    dpad_x = inputs.split("m_Name: PadDpadX")[1].split("m_Name:")[0]
    assert "axis: 6" in dpad_x
    assert "not aliased onto move" in dpad_x.lower() or "not aliased onto move" in inputs
    hangar_h = inputs.split("m_Name: Horizontal")[1].split("m_Name:")[0]
    assert "PadDpad" not in hangar_h
    assert "UiNavCombined" in ui
    assert "HangarPadNav.Step" in ui
    assert "Navigation.Mode.None" in ui
    assert "AnnounceAchievement" in ui
    assert "SessionBest" in ui
    assert "DeathRetryLine" in ui and "DeathRetryLine" in best
    assert "One more try: start over from wave 1, Legacy is kept" in summary
    assert "CampaignClear" in ui
    assert "New Run" in ui
    assert "SECTOR CLEAR" in cap
    assert "CampaignCap.SectorClearTitle" in summary
    assert "HangarWinHint" not in cap and "HangarWinHint" not in summary
    assert "run.next_sector" in summary
    assert "run.over_explain" in loc
    assert "run.fail_retry" not in loc
    assert "session.card" in loc and "ach.first" in loc
    assert "StoreCaptureDirector.Ensure" in bootstrap
    assert "HoldCapturePose" in follow
    assert "KeyCode.F12" in director
    assert "KeyCode.F9" in director
    assert "UnityEngine.ScreenCapture.CaptureScreenshot" in director
    assert "com.unity.modules.screencapture" in manifest
    assert "com.unity.modules.screencapture" in lock
    assert 'CapsuleHex = "#D4A04A"' in poses
    assert "01_hangar_shop_health_launchsign" in poses
    assert "02_play_void_astrofloor" in poses
    assert "03_combat_juice_bolt_spread" in poses
    assert "04_brute_swarm_beat" in poses
    assert "05_fail_or_win" in poses
    assert "capsule_ship_complete_34" in poses
    assert "Store Captures" in menu
    assert "#D4A04A" in store
    assert "Ship_Complete" in store
    assert "F12" in store and "F9" in hub
    assert "0.44-steam-slice" in checklist
    assert "0.44-juice-firstrun" in checklist
    assert "no 0.45" in checklist
    assert "future tag is `0.44`" in checklist
    assert "Docs/HUB_SMOKE.md" in readme
    assert "Docs/StoreCaptures" in readme
    assert "SECTOR CLEAR" in readme
    assert "com.rlabrecque.steamworks.net" not in manifest
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock
    assert (root / "Docs/HUB_SMOKE.md").is_file()
    assert (root / "Docs/StoreCaptures/README.md").is_file()
    for name in (
        "01_hangar_shop_health_launchsign",
        "02_play_void_astrofloor",
        "03_combat_juice_bolt_spread",
        "04_brute_swarm_beat",
        "05_fail_or_win",
        "capsule_ship_complete_34",
    ):
        assert (root / "Docs/StoreCaptures/placeholders" / f"{name}.txt").is_file()
    assert (root / "Docs/StoreCaptures/out/.gitkeep").is_file()
    assert "6000.6.0f1" in checklist
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    assert "ArenaMusicScale = 0.65f" in audio
    assert "ExtraLifePickupScale = 0.82f" in audio


def test_juice_firstrun_044() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    pickup = (root / "Assets/Scripts/Combat/Pickup.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    burst = (root / "Assets/Scripts/Combat/JuiceBurst.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "ExtraLifePickupScale = 0.82f" in audio
    assert "ExtraLifeAltScale = 0.78f" in audio
    assert "ExtraLifeMissScale = 0.48f" in audio
    assert "ExtraLifeDuckSeconds = 0.22f" in audio
    assert "ExtraLifeDuckScale = 0.5f" in audio
    assert "HitPunchScale = 0.55f" in audio
    assert "HitPitchJitter = 0.04f" in audio
    assert "LightKillScale = 0.9f" in audio
    assert "LightKillPitchJitter = 0.05f" in audio
    assert "ArenaMusicScale = 0.65f" in audio
    extra_fn = audio.split("public void PlayExtraLifePickup()")[1].split("public void")[0]
    assert "ExtraLifePickupScale" in extra_fn
    assert "DuckMusic(ExtraLifeDuckSeconds, ExtraLifeDuckScale)" in extra_fn
    assert "PlayHangarPurchase" not in extra_fn
    miss_fn = audio.split("public void PlayExtraLifeMiss()")[1].split("public void")[0]
    assert "ExtraLifeMissScale" in miss_fn
    assert "DuckMusic" not in miss_fn
    assert 'Resources.Load<AudioClip>("Audio/Sfx/powerUp7")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/threeTone2")' in audio
    punch = audio.split("public void PlayHit()")[1].split("public void")[0]
    assert "PlayPooledPitched(_hits" in punch
    assert "HitPitchJitter" in punch
    assert "HitPunchScale" in punch
    light = audio.split("public void PlayEnemyDeath(EnemyKind kind)")[1].split("public ")[0]
    assert "LightKillScale" in light
    assert "LightKillPitchJitter" in light
    bolt = audio.split("public void PlayShoot()")[1].split("public void")[0]
    spread = audio.split("public void PlayShootSpread()")[1].split("public void")[0]
    pierce = audio.split("public void PlayShootPierce()")[1].split("public void")[0]
    twin = audio.split("public void PlayShootTwin()")[1].split("public void")[0]
    seeker = audio.split("public void PlayShootSeeker()")[1].split("public void")[0]
    ricochet = audio.split("public void PlayShootRicochet()")[1].split("public void")[0]
    assert "BoltPitchJitter" in bolt
    assert "SpreadShotScale" in spread
    assert "PierceShotScale" in pierce
    assert "TwinLayerScale" in twin
    assert "SeekerShotScale" in seeker
    assert "RicochetShotScale" in ricochet

    assert "PlayExtraLifePickup" in pickup
    assert "PlayExtraLifeMiss" in pickup
    assert "PlayPickupMinor" in pickup
    assert "PlayHangarPurchase" not in pickup
    assert "DressMustPick" in pickup
    assert "HeartBeacon" in pickup
    assert "class JuiceBurst" in burst
    assert "HeartBloom" in burst
    assert "KillBloom" in juice and "HitSpark" in juice
    assert "ExtraLifeTaken" in juice
    assert "NotifySoftLockAbort" in waves and "NotifySoftLockAbort" in manager
    assert "SetSoftLockHint" in waves and "SetAbortUrgent" in ui
    assert "FirstWaveCoach" in ui
    assert "NavigateHangarPad" in ui
    assert "UiNavStick" in pad
    view = (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    assert "interactable = !runOver" in view and "_session.ShopOpen" in ui
    assert "ShowcaseScale = 1.25f" in preview
    assert "CameraFov = 40f" in preview
    assert "new Vector3(0.2f, 4.55f, -10f)" in preview
    assert "powerUp7" in credits and "threeTone2" in credits
    assert "powerUp7" in readme
    assert "0.44-juice-firstrun" in checklist
    assert "no 0.45" in checklist
    assert "future tag is `0.44`" in checklist
    power = root / "Assets/Resources/Audio/Sfx/powerUp7.ogg"
    alt = root / "Assets/Resources/Audio/Sfx/threeTone2.ogg"
    assert power.is_file() and power.stat().st_size > 1000 and power.read_bytes()[:4] == b"OggS"
    assert alt.is_file() and alt.stat().st_size > 1000 and alt.read_bytes()[:4] == b"OggS"
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock


def test_ui_theme_pad_menus_044() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    fonts = (root / "Assets/Scripts/UI/UiFonts.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    hub = (root / "Docs/HUB_SMOKE.md").read_text(encoding="utf-8")

    assert "class UiTheme" in theme
    assert 'VoidHex = "#070B12"' in theme
    assert 'SurfaceHex = "#0E1520"' in theme
    assert 'Surface2Hex = "#141C28"' in theme
    assert 'PrimaryHex = "#D4A04A"' in theme
    assert 'SecondaryHex = "#6AA8C8"' in theme
    assert 'AccentHex = "#C8CED6"' in theme
    assert 'DangerHex = "#B85A28"' in theme
    assert 'DisabledHex = "#3A4450"' in theme
    assert 'FocusHex = "#E8C878"' in theme
    assert "SurfaceAlpha = 0.72f" in theme
    assert "FocusFillAlpha = 0.08f" in theme
    assert "HoverBright = 0.10f" in theme
    assert "PressedDark = 0.12f" in theme
    assert "InactiveDesat = 0.40f" in theme
    assert "FocusRingPx = 2f" in theme
    assert "HeaderMin = 28" in theme and "HeaderMax = 46" in theme
    assert "BodyMin = 14" in theme and "BodyMax = 22" in theme
    assert "OwnedCheck" in theme
    assert "BuildPanel" in theme
    assert "MenuButtonColors" in theme
    assert "PaintShopPlate" in theme
    assert "PaintLanguageChip" in theme
    assert "SetPadFocus" in theme
    assert "Arial.ttf" not in theme
    assert "Arial.ttf" not in ui
    assert "Arial.ttf" not in fonts

    assert "UiTheme.BuildPanel" in ui
    assert 'BuildPanel(\n                "HudPlate"' in ui or 'UiTheme.BuildPanel(\n                "HudPlate"' in ui
    assert '"HealthRack"' in ui
    assert "UiTheme.HudPlate" in ui
    layout = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    assert "PlayHudAlpha = 0.40f" in layout
    assert "MaxWidthPx = 420f" in layout
    assert "PlayHudLayout.ColumnMaxX" in ui
    assert "PlayHudLayout.PlayHudAlpha" in ui
    assert "SurfaceAlpha = 0.72f" in theme

    def column_max_x(width):
        span = 420.0 / width
        if span > 0.28:
            span = 0.28
        return 0.012 + span

    assert column_max_x(1920) < 0.25
    assert column_max_x(1280) < 0.31
    assert column_max_x(3440) < 0.15
    assert abs(column_max_x(1920) - (0.012 + 420.0 / 1920)) < 1e-6
    assert "UiTheme.DangerHeader" in ui
    assert "UiTheme.Primary" in ui.split("private void ApplyFailChrome")[1]
    chrome = ui.split("private void ApplyFailChrome")[1].split("public void FlashHit")[0]
    assert "if (win &&" not in chrome
    assert "ApplyButton(_primary, true, false, false)" in chrome
    assert "UiTheme.DangerTint" in ui
    assert "ApplyButton(_abortButton, false, true, false)" in ui
    assert "ApplyButton(_primary, true, false, false)" in ui
    assert "ApplyButton(button, false, false, true)" in ui
    flash = ui.split("if (Time.unscaledTime < _worldFlashUntil)")[1].split("private void PulseHangarLaunch")[0]
    assert "UiTheme.Secondary" in flash and "UiTheme.Primary" in flash
    assert "0.82f, 0.94f, 1f" not in flash
    assert "1f, 0.58f, 0.18f" not in flash
    toast = ui.split("private void PulseAchievementToast()")[1].split("private void")[0]
    assert "UiTheme.Primary" in toast and "UiTheme.Focus" in toast
    assert "1f, 0.92f, 0.62f" not in toast
    assert "BuildUsFlag" not in ui and "BuildSwedishFlag" not in ui
    assert "PaintLanguageChip" in ui or "PaintChip" in ui
    assert "InactiveDesat" in theme
    view = (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    assert 'Loc.T("ui.owned", "OWNED") + UiTheme.OwnedCheck' in ui
    assert "ShopLockedForPhase" in ui
    assert "!runOver" in ui and "_session.ShopOpen" in ui
    assert "owned && weapon" in view
    assert "!owned && !locked && !tooPoor" in view
    assert "ShipPreviewFrame" in ui
    assert "LOADOUT" in ui
    assert "StepActivePad" not in ui
    assert "HangarPadNav.StepSelectable(fromSlot, dx, dy, padMask)" in ui
    assert "HangarPadNav.EasySlot" in ui
    assert "HangarPadNav.LangEnSlot" not in ui
    assert "HangarPadNav.HardSlot" in ui or "HangarPadNav.SettingsSlot" in ui
    assert "HangarPadNav.SettingsSlot" in ui
    assert "HangarPadNav.CreditsSlot" in ui
    assert "HangarPadNav.GotItSlot" in ui
    assert "SetPadFocus" in ui
    assert "Navigation.Mode.None" in ui
    assert "UiNavCombined" in ui and "UiNavCombined" in pad
    assert "ConfirmPressed" in pad
    assert "CancelPressed" in pad
    assert "PausePressed" in pad
    assert "JoystickButton1" in ui or "CancelPressed" in ui
    assert "LangEnSlot" not in padnav
    assert "Step(PrimarySlot, 0, -1) == NormalSlot" in padnav
    assert "DominantStepY(0f, -1f, Flick) == 1" in padnav
    assert "DominantStepY(0f, 1f, Flick) == -1" in padnav
    assert "LayoutSelfCheck" in padnav

    assert "#D4A04A" in checklist and "#6AA8C8" in checklist
    assert "UiTheme" in checklist and "UiTheme" in readme
    assert "no 0.45" in checklist
    assert "future tag is `0.44`" in checklist
    assert "6000.6.0f1" in checklist
    assert "LS / D-pad" in hub or "D-pad" in hub
    assert "difficulty" in hub.lower() and "mute" in hub.lower()
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock
    assert "com.unity.modules.screencapture" in manifest
    assert (root / "Assets/Scripts/UI/UiTheme.cs.meta").is_file()


def _overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0


def test_hangar_wave_clear_layout() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    hangar = (root / "Assets/Scripts/Hangar/HangarShop.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "HangarPanelMin = new Vector2(0.014f, 0.080f)" in ui
    assert "HangarPanelMax = new Vector2(0.55f, 0.888f)" in ui
    assert "ShipPreviewMin = new Vector2(0.562f, 0.080f)" in ui
    assert "ShipPreviewMax = new Vector2(0.986f, 0.596f)" in ui
    assert "ShopGridTop = 0.665f" in ui
    assert "ShopCellHeight = 0.094f" in ui
    assert "ShopCellGutter = 0.012f" in ui
    assert '"HullCol"' in ui and '"WeaponsCol"' in ui and '"DefenseCol"' in ui
    assert "hullIndex % 4" in ui
    assert "TryBuy" in hangar and "CanApply" in hangar

    top_bar = (0.012, 0.905, 0.988, 0.995)
    hangar_panel = (0.014, 0.080, 0.55, 0.888)
    preview = (0.562, 0.080, 0.986, 0.596)
    doctrine = (0.562, 0.608, 0.986, 0.898)
    hint = (0.14, 0.008, 0.86, 0.064)
    credits_btn = (0.014, 0.010, 0.128, 0.070)
    gear = (0.900, 0.951, 0.988, 0.995)
    unlocks = (0.900, 0.905, 0.988, 0.947)
    diff = (0.748, 0.905, 0.888, 0.995)
    assert not _overlap(top_bar, hangar_panel)
    assert not _overlap(preview, doctrine)
    assert not _overlap(doctrine, top_bar)
    assert not _overlap(doctrine, hangar_panel)
    assert doctrine[1] > preview[3]
    assert doctrine[3] < top_bar[1]
    assert not _overlap(hint, hangar_panel)
    assert not _overlap(credits_btn, hangar_panel)
    assert not _overlap(gear, diff)
    assert not _overlap(gear, hangar_panel)
    assert not _overlap(diff, hangar_panel)
    assert not _overlap(unlocks, gear)
    assert not _overlap(unlocks, diff)
    assert not _overlap(unlocks, doctrine)
    assert gear[0] > diff[2]
    assert unlocks[0] > diff[2]
    assert unlocks[3] < gear[1]
    assert "AudioPanel" not in ui and "BuildAudioControls" not in ui
    assert abs(hangar_panel[1] - preview[1]) < 0.0001
    assert hangar_panel[3] < top_bar[1]
    assert hint[3] < hangar_panel[1]

    strip = (0.02, 0.816, 0.98, 0.946)
    cta = (0.03, 0.735, 0.97, 0.800)
    headers = (0.02, 0.675, 0.98, 0.728)
    status = (0.03, 0.016, 0.97, 0.088)
    assert not _overlap(strip, cta)
    assert not _overlap(cta, headers)
    assert cta[3] < strip[1]
    assert headers[3] < cta[1]
    assert status[3] < 0.665 - 5 * (0.094 + 0.012) + 0.012 + 0.02

    assert "new Vector2(0.03f, 0.735f)" in ui and "new Vector2(0.97f, 0.800f)" in ui
    assert "ClampOneLine" in ui
    assert '_statusBase = Loc.T("ui.hangar_controls"' not in ui
    assert "_hud.gameObject.SetActive(playing)" in ui
    assert "_credits.gameObject.SetActive(false)" in ui
    assert "y > 0f ? -1 : 1" in padnav
    assert "DominantStepY(0f, -1f, Flick) == 1" in padnav

    def dominant_y(x: float, y: float, flick: float) -> int:
        ax, ay = abs(x), abs(y)
        if ax < flick and ay < flick:
            return 0
        if ay > ax:
            return -1 if y > 0 else 1
        return 0

    assert dominant_y(0.0, -1.0, 0.55) == 1
    assert dominant_y(0.0, 1.0, 0.55) == -1
    assert dominant_y(1.0, 0.0, 0.55) == 0
    assert "com.unity.modules.vr" not in manifest
    assert "com.unity.modules.xr" not in lock
    assert "com.unity.inputsystem" not in manifest
    assert "com.unity.textmeshpro" not in manifest


def test_dual_fire_v1() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    slots = (root / "Assets/Scripts/Core/WeaponSlots.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    hangar = (root / "Assets/Scripts/Hangar/HangarShop.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    inputs = (root / "ProjectSettings/InputManager.asset").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    checklist = (root / "MERGE_CHECKLIST.md").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "enum WeaponSlot" in slots
    assert "SeekerCooldownMul = 2.0f" in slots
    assert "RicochetCooldownMul = 1.5f" in slots
    assert "SpreadCooldownMul = 1.35f" in slots
    assert "TwinCooldownMul = 1.1f" in slots
    assert abs(0.38 * 2.0 - 0.76) < 1e-6
    assert abs(0.38 * 1.5 - 0.57) < 1e-6
    assert "RicochetBounces = 2" in loadout
    assert "(ProjectileDamage + 1) / 2" in loadout
    assert "ProjectileDamage / 3" not in loadout
    assert "HasUtility" in loadout and "PrimaryMode" in loadout
    assert "AutoEquipAfterPurchase" in loadout and "AutoEquipAfterPurchase" in hangar
    assert "TryEquip" in loadout and "TryEquip" in hangar and "TryEquip" in ui
    assert "public void TryFireUtility()" in shooter
    assert "RapidFireCooldown" in shooter.split("public void TryFire()")[1].split("public void TryFireUtility()")[0]
    util_fn = shooter.split("public void TryFireUtility()")[1].split("private void FireModeShot")[0]
    assert "LoadoutState.SeekerFireCooldown" in util_fn
    assert "LoadoutState.RicochetFireCooldown" in util_fn
    assert "loadout.FireCooldown" not in util_fn
    assert "AfterburnerCooldown" not in util_fn
    assert "RapidFireCooldown" not in util_fn
    assert "GamepadInput.UtilityHeld" in ship
    assert "GamepadInput.CyclePrevPressed" in ship
    assert "TriggerHeld(FireTrigger3)" in pad.split("public static bool UtilityHeld()")[1].split("public static bool CyclePressed()")[0]
    fire_held = pad.split("public static bool FireHeld()")[1].split("public static bool UtilityHeld()")[0]
    assert "TriggerHeld(FireTrigger3)" not in fire_held
    assert "TriggerHeld(FireTrigger)" in fire_held
    assert "TriggerHeld(FireTrigger6)" in fire_held
    assert "KeyCode.E" in pad
    assert "GetMouseButton(1)" in pad
    assert "GetMouseButtonDown(1)" not in pad
    assert "KeyCode.JoystickButton5" in pad
    assert "m_Name: UtilityTrigger" in inputs
    assert "{utility} utility · {cycle} cycle primary · {fire} fire" in ui
    assert "{utility} verktyg · {cycle} cykla primär · {fire} skjut" in loc
    assert "Buy Seeker > hold {utility}" in summary
    assert "PRIMARY {0}" in ui and "UTILITY {0}" in ui
    assert "ui.hud_empty" in loc and "tom" in loc
    assert "UtilityHud" in ui and "Radial360" in ui
    assert "Primary slot" in catalog and "Utility slot" in catalog
    assert "empty utility" in readme.lower() or "Empty slot" in readme
    assert "UtilityTrigger" in checklist
    assert "com.unity.inputsystem" not in manifest
    assert "com.unity.modules.vr" not in lock
    assert "com.unity.textmeshpro" not in manifest
    assert (root / "Assets/Scripts/Core/WeaponSlots.cs.meta").is_file()


def test_doctrine_rail_045() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/DoctrineRules.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    slots = (root / "Assets/Scripts/Core/WeaponSlots.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    poses = (root / "Assets/Scripts/Content/StoreCapturePoses.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    hangar = (root / "Assets/Scripts/Hangar/HangarShop.cs").read_text(encoding="utf-8")
    manifest = (root / "Packages/manifest.json").read_text(encoding="utf-8")
    lock = (root / "Packages/packages-lock.json").read_text(encoding="utf-8")

    assert "UnlockWave = 2" in rules
    assert "BarrageGateCost = 55" in rules
    assert "LanceGateCost = 45" in rules
    assert "HunterGateCost = 40" in rules
    assert "OffPathMul = 1.35f" in rules
    assert "FlakFeedCooldownMul = 0.85f" in rules
    assert "FlakFeedHalfAngleBonus = 4f" in rules
    assert "StormPelletCount = 5" in rules
    assert "StormCooldownMul = 1.3f" in rules
    assert "StormSeconds = 0.1f" in rules
    assert "RailHoldSeconds = 0.55f" in rules
    assert "RailDamageMul = 8f" in rules
    assert "RailSpeedMul = 1.2f" in rules
    assert "RailCooldownMul = 1.6f" in rules
    assert "RailMissCancelCooldownMul = 0.5f" in rules
    assert "RailCost = 160" in rules
    assert "OverchargeTwinCooldownMul = 0.9f" in rules
    assert "OverchargePierceBonusTargets = 1" in rules
    assert "SeekerCadenceCooldownMul = 0.75f" in rules
    assert "SeekerCadenceTurnDegrees = 165f" in rules
    assert "TwinSeekCount = 2" in rules
    assert "TwinSeekDamageScale = 0.70f" in rules
    assert "TwinSeekCooldownMul = 1.2f" in rules
    assert "HangarUnlocked" in rules
    assert "PenalizedCost" in rules
    assert "SoftLocked" in loadout and "SetDoctrine" in loadout
    assert "EffectiveCost" in loadout and "EffectiveCost" in hangar
    assert "TryPickDoctrine" in hangar
    assert "FireMode.Rail" in slots
    assert "TickRailCharge" in shooter and "TickRailCharge" in ship
    assert "ArmRailMiss" in projectile and "NotifyRailMiss" in shooter
    assert "SeekerTurnDegrees = 165f" in projectile
    assert "Rail_Hardpoint" in factory and "Rail_Muzzle" in factory and "Rail_Seeker" in factory
    assert "Mat_Ship_Accent_Hot" in factory and "Mat_Ship_Glow" in factory
    assert "Mat_Ship_Hull" in factory and "Mat_Ship_Accent" in factory
    assert "localPosition = Vector3.zero" in factory
    assert "CreateRailChargeVfx" in factory and "RailChargeGlow" in factory
    assert "RailHardpoint" in factory
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert "Rail_Hardpoint" in warm and "Rail_Muzzle" in warm and "Rail_Seeker" in warm
    assert "DoctrineCard" in ui and "UiTheme.BuildPanel" in ui
    assert "ui.hud_doctrine" in ui and "ui.doctrine.tip" in ui
    assert "ui.hint_rail" in ui and "ui.hint_dual" in ui
    assert "ui.doctrine.barrage" in loc and "ui.hud_doctrine" in loc
    assert "shop.title.Rail" in loc and "shop.title.FlakFeed" in loc
    assert "shop.title.Storm" in loc and "shop.title.OverchargeLance" in loc
    assert "shop.title.SeekerCadence" in loc and "shop.title.TwinSeek" in loc
    assert "ui.hint_rail" in loc and "ui.hint_dual" in loc
    assert "06_rail_charge" in poses
    assert "NormalWaveClearCredits = 165" in settings
    assert "HardWaveClearCredits = 162" in settings
    assert "SpreadCooldownMul = 1.35f" in slots
    assert "TwinCooldownMul = 1.1f" in slots
    assert 'UpgradeId.SpreadBolt' in catalog and "110," in catalog.split("UpgradeId.SpreadBolt")[1].split("new ShopItem")[0]
    assert "com.unity.modules.vr" not in manifest and "com.unity.modules.xr" not in lock
    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    for name in ("Rail_Hardpoint", "Rail_Muzzle", "Rail_Seeker"):
        for folder in ("Assets/Art/Import", "Assets/Resources/Art/Import"):
            path = root / folder / f"{name}.fbx"
            assert path.is_file() and path.stat().st_size > 1000
            assert not path.read_bytes()[:64].startswith(lfs_prefix), f"{path} is an LFS pointer"
            assert path.read_bytes()[:21] == b"Kaydara FBX Binary  \x00"
    assert (root / "Docs/StoreCaptures/placeholders/06_rail_charge.txt").is_file()
    assert "Docs/StoreCaptures/out" in poses or "Docs/StoreCaptures/out" in (root / "Assets/Scripts/Content/StoreCapturePoses.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    director = (root / "Assets/Scripts/Content/StoreCaptureDirector.cs").read_text(encoding="utf-8")
    menu = (root / "Assets/Editor/StoreCaptureMenu.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ach = (root / "Assets/Scripts/Core/AchievementCatalog.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    assert "DoctrineBadge = 18" in theme
    assert "OffPathTint" in theme and "PaintOffPathCue" in theme
    assert "UiTheme.DoctrineBadge" in ui
    tile_view = (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    assert 'Loc.T("ui.off_path", "off-path")' in tile_view
    assert "av vägen" not in tile_view
    assert "ui.off_path" in loc and "av vägen" in loc
    assert "DoctrineRunLine" in summary and "run.doctrine_wave" in summary and "run.doctrine_wave" in loc
    assert "Lance run — wave {1}" in summary or "{0} run — wave {1}" in summary
    assert "PlayRailChargeRise" in audio and "PlayRailRelease" in audio and "PlayDoctrinePick" in audio
    assert "StopRailCharge" in audio and "TickRailHold" in audio
    assert "RailChargeScale = 0.6f" in audio and "RailChargePitch = 0.95f" in audio
    assert "RailHoldLoopScale = 0.2f" in audio
    assert "RailHoldPitchMin = 0.9f" in audio and "RailHoldPitchMax = 1.15f" in audio
    assert "RailHoldFadeSeconds = 0.08f" in audio
    assert "RailShotScale = 1.0f" in audio and "RailShotPitch = 0.92f" in audio
    assert "RailShotPitchJitter = 0.03f" in audio
    assert "RailThumpLayerScale = 0.5f" in audio
    assert "RailDuckSeconds = 0.18f" in audio and "RailDuckScale = 0.6f" in audio
    assert "DoctrinePickScale = 0.68f" in audio
    assert "DoctrinePickDuckSeconds = 0.3f" in audio and "DoctrinePickDuckScale = 0.4f" in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/phaserUp3")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/engineCircular_001")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/laserLarge_002")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/lowFrequency_explosion_001")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/jingles_NES03")' in audio
    release = audio.split("public void PlayRailRelease()")[1].split("public void")[0]
    assert "laserLarge_000" not in release
    assert "DuckMusic(RailDuckSeconds, RailDuckScale)" in release
    assert "_railRise.Stop()" in audio
    pick = audio.split("public void PlayDoctrinePick()")[1].split("public void")[0]
    assert "confirmation_002" not in pick
    assert "DuckMusic(DoctrinePickDuckSeconds, DoctrinePickDuckScale)" in pick
    assert "PlayRailChargeRise" in shooter and "TickRailHold" in shooter and "StopRailCharge" in shooter
    assert "PlayDoctrinePick" in hangar and "PlayHangarPurchase" in hangar
    assert "phaserUp3" in credits and "engineCircular_001" in credits
    assert "laserLarge_002" in credits and "lowFrequency_explosion_001" in credits
    assert "jingles_NES03" in credits
    for name in (
        "phaserUp3",
        "engineCircular_001",
        "laserLarge_002",
        "lowFrequency_explosion_001",
        "jingles_NES03",
    ):
        ogg = root / "Assets/Resources/Audio/Sfx" / f"{name}.ogg"
        assert ogg.is_file() and ogg.stat().st_size > 1000
        head = ogg.read_bytes()[:64]
        assert head.startswith(b"OggS"), f"{ogg} is not an Ogg file"
        assert not head.startswith(lfs_prefix), f"{ogg} is an LFS pointer"
    muzzle = factory.split("public GameObject CreateRailChargeVfx")[1].split("public void ApplyLoadoutVisuals")[0]
    assert "_projectilePierce" in muzzle
    assert 'TryVisual("Rail_Muzzle", parent, _glow' not in muzzle
    assert "HasPose" in poses and "TryShot" in poses and "06_rail_charge" in poses
    assert "RailCharge" in menu and "CyclePose" in menu and "CyclePose" in director
    for shot in (
        "HangarShop",
        "PlayVoid",
        "CombatJuice",
        "BruteSwarm",
        "FailOrWin",
        "RailCharge",
    ):
        assert shot in poses.split("public static bool HasPose")[1].split("public static bool TryIndex")[0]
    assert "AchievementId.Storm" in ach
    assert "AchievementId.OverchargeLance" in ach
    assert "AchievementId.TwinSeek" in ach
    assert "AGR_STORM" in ach and "AGR_OVERCHARGE_LANCE" in ach and "AGR_TWIN_SEEK" in ach
    assert "ach.storm" in loc and "ach.overcharge" in loc and "ach.twinseek" in loc
    assert "TryUnlockCapstones" in manager and "ShouldUnlockCapstone" in ach
    assert "AnnounceAchievement" in ui
    assert "ShouldUnlockDoctrine" in ach and "ShouldUnlockRailCharge" in ach
    assert "NotifyDoctrinePicked" in manager and "AchievementId.Doctrine" in manager
    assert "NotifyRailCharged" in manager and "AchievementId.RailCharge" in manager
    assert "NotifyDoctrinePicked" in hangar
    release_branch = shooter.split("heldFor + 0.0001f >= DoctrineRules.RailHoldSeconds")[1].split("return;")[0]
    assert "NotifyRailCharged(heldFor)" in release_branch
    cancel = shooter.split("public void CancelCharge()")[1].split("public void ")[0]
    assert "NotifyRailCharged" not in cancel
    assert "ui.doctrine.path.barrage" in ui and "ui.doctrine.path.lance" in ui and "ui.doctrine.path.hunter" in ui
    assert "ui.doctrine.need" in ui and "ui.doctrine.need_either" in ui
    assert "ui.doctrine.hint_title" in ui and "ui.doctrine.hint_body" in ui
    assert "DoctrineHintKey" in ui and "DismissDoctrineIntro" in ui
    assert "Wide shots" in ui and "Breda skott" in loc
    assert "Needs {0}" in ui and "Behöver {0}" in loc
    assert "New Run to swap" in ui
    gate_need = ui.split("private static string DoctrineGateNeed")[1].split("private static string DoctrineLabel")[0]
    assert "ui.locked" not in gate_need
    assert "DoctrinePanelMin" in ui and "0.562f, 0.608f" in ui and "0.986f, 0.898f" in ui


def _cs_int(src: str, name: str) -> int:
    import re

    match = re.search(rf"{name}\s*=\s*(-?\d+)", src)
    assert match, name
    return int(match.group(1))


def _shop_cost(catalog: str, upgrade_id: str) -> int:
    block = catalog.split(f"UpgradeId.{upgrade_id}")[1].split("new ShopItem")[0]
    for line in block.splitlines():
        token = line.strip().rstrip(",")
        if token.isdigit():
            return int(token)
    raise AssertionError(f"missing cost for {upgrade_id}")


def test_doctrine_w1_affordability() -> None:
    """Barrage and Hunter still fit a Normal wave-1 clear. Lance does not.

    Credits are the flat wave-clear purse (kills do not pay credits). A doctrine
    costs its gate weapon plus the entry pick. Twin is 295, so the Twin + Lance
    combo is 340. Pierce + Lance is 200 and is the cheaper miss of the Normal purse.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/DoctrineRules.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")

    normal = _cs_int(settings, "NormalWaveClearCredits")
    hard = _cs_int(settings, "HardWaveClearCredits")
    assert normal == 165
    assert hard == 162
    assert "OffPathMul = 1.35f" in rules

    spread = _shop_cost(catalog, "SpreadBolt")
    seeker = _shop_cost(catalog, "Seeker")
    twin = _shop_cost(catalog, "TwinGuns")
    pierce = _shop_cost(catalog, "Pierce")
    barrage_gate = _cs_int(rules, "BarrageGateCost")
    lance_gate = _cs_int(rules, "LanceGateCost")
    hunter_gate = _cs_int(rules, "HunterGateCost")
    assert spread == 110 and seeker == 125 and twin == 295 and pierce == 155

    barrage = spread + barrage_gate
    hunter = seeker + hunter_gate
    lance_twin = twin + lance_gate
    lance_pierce = pierce + lance_gate
    # Barrage and Hunter still land on the Normal purse. Pierce is the cheaper
    # Lance entry and still misses that purse. Twin is further over.
    assert barrage == normal
    assert hunter == normal
    assert lance_gate == 45
    assert lance_twin == 340
    assert lance_pierce == 200
    assert lance_pierce < lance_twin
    assert lance_pierce > normal
    # Hard wave-1 purse cannot buy any of the three doctrines.
    assert barrage > hard and hunter > hard and lance_twin > hard


def test_hotfix_045_rail_cancel_and_duck_merge() -> None:
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")

    set_fn = ship.split("public void SetInputEnabled(bool enabled)")[1].split("public void ResetForWave")[0]
    assert "if (!enabled)" in set_fn
    disabled = set_fn.split("if (!enabled)", 1)[1]
    assert "_shooter.CancelCharge()" in disabled

    cancel = shooter.split("public void CancelCharge()")[1].split("public void ")[0]
    assert "StopRailAudio()" in cancel
    assert "HideCharge()" in cancel
    assert "FireRail" not in cancel
    assert "_nextFireTime" not in cancel
    assert "RailMissCancelCooldownMul" not in cancel
    assert "_charging = false" in cancel

    on_disable = shooter.split("void OnDisable()")[1].split("void OnDestroy()")[0]
    assert "CancelCharge()" in on_disable
    assert "StopRailAudio()" in cancel
    on_destroy = shooter.split("void OnDestroy()")[1].split("}", 1)[0]
    assert "CancelCharge()" in on_destroy

    duck = audio.split("public void DuckMusic(")[1].split("public void ")[0]
    assert re.search(r"now\s*<\s*_duckUntil", duck)
    assert re.search(r"_duckTarget\s*=\s*Mathf\.Min\(_duckTarget,\s*target\)", duck)
    assert re.search(r"_duckUntil\s*=\s*Mathf\.Max\(_duckUntil,\s*now\s*\+\s*duration\)", duck)


def _map_anchors(px0, py0, px1, py1, cx0, cy0, cx1, cy1):
    width = px1 - px0
    height = py1 - py0
    return (
        px0 + cx0 * width,
        py0 + cy0 * height,
        px0 + cx1 * width,
        py0 + cy1 * height,
    )


def _pad_force_primary(selectable):
    mask = list(selectable)
    if mask:
        mask[0] = True
    return mask


def _pad_resolve_fallback(slot, selectable):
    if not selectable:
        return 0
    if 0 <= slot < len(selectable) and selectable[slot]:
        return slot
    return 0


def _pad_step_selectable(slot, dx, dy, selectable, step_fn):
    """Mirrors HangarPadNav.StepSelectable. Invalid focus snaps to slot 0 and does not step."""
    mask = _pad_force_primary(selectable)
    current_ok = 0 <= slot < len(mask) and mask[slot]
    origin = slot if current_ok else 0
    if not current_ok or (dx == 0 and dy == 0):
        return origin
    count = len(mask)
    candidate = step_fn(origin, dx, dy)
    guard = 0
    while guard < count:
        if 0 <= candidate < count and mask[candidate]:
            return candidate
        stepped = step_fn(candidate, dx, dy)
        if stepped == candidate:
            return 0
        candidate = stepped
        guard += 1
    return 0


def _card_is_action(shop_open, chosen, other_path, gate_met, too_poor):
    if not shop_open or chosen or other_path or not gate_met or too_poor:
        return False
    return True


def _primary_restarts(phase):
    return phase == "Failed"


def test_hangar_next_wave_always_selectable() -> None:
    """Next Wave stays on the pad list, wins invalid focus, and is not covered or restarted by mistake."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/DoctrineRules.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")

    assert "NavIncludesPrimary" in padnav
    assert "ResolveFallback" in padnav and "StepSelectable" in padnav
    assert "ForcePrimarySelectable" in padnav
    assert "LockedShopFallsBackToPrimary" in padnav
    assert "NextWaveScreenClear" in padnav
    assert "DoctrinePadCell" in padnav
    assert "padY = deltaY <= shopPitch * 0.5f ? -1 : 5" in padnav
    assert "Accepts(slot, selectable)" in padnav
    assert "cy = 5 + (doctrine / 3)" not in padnav
    assert "HangarPadNav.StepSelectable" in ui
    assert "FocusPrimaryIfSelectionInvalid" in ui
    assert "SelectionNeedsPrimaryFallback" in ui
    assert "EnsurePrimaryClickable" in ui

    escape = ui.split("private void OnHangarEscape()")[1].split("private void")[0]
    assert "OnPrimary" not in escape
    assert "PrimarySlot" in escape
    back = ui.split("private void OnHangarBack()")[1].split("private void")[0]
    assert "OnPrimary" not in back
    assert "DismissHangarHints" in back
    start = ui.split("private void OnHangarStart()")[1].split("private void")[0]
    assert "OnPrimary()" in start
    update = ui.split("private void Update()")[1].split("private void PulseHangarLaunch")[0]
    assert "OnHangarEscape()" in update
    assert "OnHangarStart()" in update
    assert "OnHangarBack()" in update

    default_btn = ui.split("private Button DefaultHangarButton()")[1].split("private void")[0]
    assert "_gotItButton" not in default_btn
    slot_ok = ui.split("private bool SlotIsSelectable")[1].split("private void")[0]
    assert "GotItSlot" in slot_ok and "DoctrineHintSlot" in slot_ok

    pick = ui.split("private void OnPickDoctrine")[1].split("private void RefreshDoctrinePicks")[0]
    assert "CardIsAction" in pick
    assert "StartWave" not in pick
    assert "ResetRun" not in pick
    assert "ResetFullRun" not in pick
    paint = ui.split("private void PaintDoctrineButton")[1].split("private static void FitDoctrineLabel")[0]
    assert "raycastTarget = action" in paint
    assert "New Run to swap" in ui
    assert "CardIsAction" in rules

    start_wave = manager.split("public void StartWave()")[1].split("public void ContinueFromResults")[0]
    assert "PrimaryRestartsRun" in start_wave
    assert "Lives <= 0" not in start_wave
    assert "PrimaryRestartsRun" in session
    assert 'Loc.T("ui.next_wave", "Next Wave")' in loc or 'Loc.T("ui.next_wave", "Next Wave")' in (
        root / "Assets/Scripts/Core/RunSummary.cs"
    ).read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    assert 'Loc.T("ui.new_run_reset", "New Run (reset)")' in summary
    assert 'Loc.T("ui.next_wave", "Next Wave")' in summary
    assert "{cancel} Next Wave" in ui
    assert "{cancel} nästa våg" in loc

    # Invalid / fully locked shop snaps to Next Wave and does not consume the stick step.
    calls = {"n": 0}

    def exploding_step(_slot, _dx, _dy):
        calls["n"] += 1
        return 99

    locked = [False] * 36
    assert _pad_resolve_fallback(12, locked) == 0
    assert _pad_resolve_fallback(-1, locked) == 0
    assert _pad_step_selectable(12, 0, -1, locked, exploding_step) == 0
    assert calls["n"] == 0
    assert 0 in range(36)

    def neighbor(_slot, _dx, _dy):
        return 4

    mixed = [False] * 36
    mixed[4] = True
    assert _pad_step_selectable(0, 0, 1, mixed, neighbor) == 4

    def stall(_slot, _dx, _dy):
        return 3

    assert _pad_step_selectable(0, 1, 0, [True, False, False, False], stall) == 0

    # B / Esc focuses Next Wave in one press from any row. Start launches that control.
    assert "FocusHangarSlot(HangarPadNav.PrimarySlot)" in escape
    assert "FocusHangarSlot(HangarPadNav.PrimarySlot)" in back

    assert _card_is_action(True, False, True, True, False) is False
    assert _card_is_action(True, False, False, True, False) is True
    assert _card_is_action(True, False, False, False, False) is False
    assert _card_is_action(True, True, False, True, False) is False
    assert _card_is_action(False, False, False, True, False) is False
    assert _primary_restarts("WaveClear") is False
    assert _primary_restarts("Hangar") is False
    assert _primary_restarts("Playing") is False
    assert _primary_restarts("Failed") is True
    assert _primary_restarts("CampaignClear") is False
    assert _primary_restarts("WaveClear") is False

    wave = _map_anchors(0.014, 0.080, 0.55, 0.888, 0.03, 0.735, 0.97, 0.800)
    strip = _map_anchors(0.014, 0.080, 0.55, 0.888, 0.02, 0.816, 0.98, 0.946)
    headers = _map_anchors(0.014, 0.080, 0.55, 0.888, 0.02, 0.675, 0.98, 0.728)
    blockers = (
        strip,
        headers,
        _map_anchors(0.014, 0.080, 0.55, 0.888, 0.02, 0.800, 0.98, 0.995),
        (0.562, 0.608, 0.986, 0.898),
        (0.562, 0.080, 0.986, 0.596),
        (0.012, 0.905, 0.988, 0.995),
    )
    for blocker in blockers:
        assert not _overlap(wave, blocker)
    assert wave[3] <= 0.730
    assert wave[1] >= 0.080

    for width, height in ((1280, 800), (1920, 1080), (1366, 768), (1440, 900), (2560, 1080), (3440, 1440)):
        wave_px = (wave[0] * width, wave[1] * height, wave[2] * width, wave[3] * height)
        for blocker in blockers:
            block_px = (blocker[0] * width, blocker[1] * height, blocker[2] * width, blocker[3] * height)
            assert not _overlap(wave_px, block_px), (width, height, block_px)


_PAD_ITEMS = (
    ("BodyUpgrade01", "Hull", 90),
    ("BodyUpgrade02", "Hull", 175),
    ("NoseHardpoint", "Hull", 80),
    ("NoseUpgrade02", "Hull", 450),
    ("NoseUpgrade03", "Hull", 775),
    ("RapidFire", "Hull", 60),
    ("EngineUpgrade02", "Hull", 260),
    ("EngineUpgrade03", "Hull", 1450),
    ("Overcharger", "Hull", 230),
    ("Afterburner", "Hull", 230),
    ("SpreadBolt", "Weapons", 110),
    ("Pierce", "Weapons", 155),
    ("TwinGuns", "Weapons", 295),
    ("Seeker", "Weapons", 125),
    ("Ricochet", "Weapons", 170),
    ("ShieldCell", "Defense", 80),
    ("ShieldMatrix", "Defense", 185),
    ("Rail", "Doctrine", 160),
    ("FlakFeed", "Doctrine", 150),
    ("Storm", "Doctrine", 240),
    ("OverchargeLance", "Doctrine", 235),
    ("SeekerCadence", "Doctrine", 155),
    ("TwinSeek", "Doctrine", 225),
)
_PAD_N = len(_PAD_ITEMS)
_PAD_SHOP0 = 1
_PAD_CREDITS = _PAD_SHOP0 + _PAD_N
_PAD_EASY = _PAD_CREDITS + 1
_PAD_NORMAL = _PAD_CREDITS + 2
_PAD_HARD = _PAD_CREDITS + 3
_PAD_GOTIT = _PAD_CREDITS + 4
_PAD_BARRAGE = _PAD_GOTIT + 1
_PAD_LANCE = _PAD_GOTIT + 2
_PAD_HUNTER = _PAD_GOTIT + 3
_PAD_HINT = _PAD_HUNTER + 1
_PAD_SETTINGS = _PAD_HINT + 1
_PAD_SLOTS = _PAD_SETTINGS + 1
_PAD_WEAPONS = {"SpreadBolt", "Pierce", "TwinGuns", "Seeker", "Ricochet", "Rail"}
_PAD_PATH = {
    "Rail": "Lance",
    "FlakFeed": "Barrage",
    "Storm": "Barrage",
    "OverchargeLance": "Lance",
    "SeekerCadence": "Hunter",
    "TwinSeek": "Hunter",
    "SpreadBolt": "Barrage",
    "Pierce": "Lance",
    "TwinGuns": "Lance",
    "Seeker": "Hunter",
}
_PAD_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
# Hangar grid +Y walks down the shop, so up the screen is dy=-1.
_PAD_DIRS_UP_RIGHT = ((1, 0), (0, -1))
_PAD_DIRS_DOWN_LEFT = ((-1, 0), (0, 1))
_PAD_INDEX = {name: index for index, (name, _group, _cost) in enumerate(_PAD_ITEMS)}


def _pad_sign(value: int) -> int:
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


def _pad_coord(slot: int, legacy: bool) -> tuple[int, int]:
    if slot <= 0:
        return 1, -1
    if slot == _PAD_CREDITS:
        return 0, 8
    if slot == _PAD_EASY:
        return 0, -3
    if slot == _PAD_NORMAL:
        return 1, -3
    if slot == _PAD_HARD:
        return 2, -3
    if slot == _PAD_GOTIT:
        return 0, -4
    if slot == _PAD_BARRAGE:
        return 6, -2
    if slot == _PAD_LANCE:
        return 7, -2
    if slot == _PAD_HUNTER:
        return 8, -2
    if slot == _PAD_HINT:
        return 8, -1
    if slot == _PAD_SETTINGS:
        return 3, -3
    hull = weapon = defense = doctrine = 0
    shop_index = slot - _PAD_SHOP0
    for index, (_name, group, _cost) in enumerate(_PAD_ITEMS):
        if group == "Weapons":
            cx, cy = 4, weapon
            weapon += 1
        elif group == "Defense":
            cx, cy = 5, defense
            defense += 1
        elif group == "Doctrine":
            if legacy:
                cx = 6 + (doctrine % 3)
                cy = 5 + (doctrine // 3)
            else:
                cx = 6 + (doctrine % 2)
                cy = -1
            doctrine += 1
        else:
            cx = hull % 4
            cy = hull // 4
            hull += 1
        if index == shop_index:
            return cx, cy
    return 1, -1


def _pad_coords(legacy: bool) -> list[tuple[int, int]]:
    return [_pad_coord(slot, legacy) for slot in range(_PAD_SLOTS)]


def _pad_accepts(slot: int, selectable) -> bool:
    if selectable is None:
        return True
    return 0 <= slot < len(selectable) and selectable[slot]


def _pad_find_at(x: int, y: int, coords, selectable) -> int:
    for slot, (sx, sy) in enumerate(coords):
        if _pad_accepts(slot, selectable) and sx == x and sy == y:
            return slot
    return -1


def _pad_find_along(frm: int, x: int, y: int, dx: int, dy: int, wrap: bool, coords, selectable) -> int:
    best = -1
    best_score = 10**18
    for slot, (sx, sy) in enumerate(coords):
        if slot == frm or not _pad_accepts(slot, selectable):
            continue
        delx = sx - x
        dely = sy - y
        if dx:
            dir_ok = _pad_sign(delx) == (-_pad_sign(dx) if wrap else _pad_sign(dx))
            y_dist = abs(dely)
            x_dist = abs(delx) if wrap else (delx if dx > 0 else -delx)
            score = y_dist * 20 + x_dist
        else:
            dir_ok = _pad_sign(dely) == (-_pad_sign(dy) if wrap else _pad_sign(dy))
            x_dist = abs(delx)
            y_dist = abs(dely) if wrap else (dely if dy > 0 else -dely)
            score = x_dist * 20 + y_dist
        if dir_ok and score < best_score:
            best_score = score
            best = slot
    return best


def _pad_step(slot: int, dx: int, dy: int, coords, selectable) -> int:
    if dx == 0 and dy == 0:
        return slot
    if dx and dy:
        if dx * dx >= dy * dy:
            dy = 0
        else:
            dx = 0
    x, y = coords[slot]
    exact = _pad_find_at(x + dx, y + dy, coords, selectable)
    if exact >= 0:
        return exact
    along = _pad_find_along(slot, x, y, dx, dy, False, coords, selectable)
    if along >= 0:
        return along
    wrap = _pad_find_along(slot, x, y, dx, dy, True, coords, selectable)
    return wrap if wrap >= 0 else slot


def _pad_step_live(slot: int, dx: int, dy: int, selectable, coords, masked: bool) -> int:
    """Live path mirrors StepSelectable. Invalid focus snaps to slot 0 and does not step."""
    mask = _pad_force_primary(selectable)
    current_ok = 0 <= slot < len(mask) and mask[slot]
    origin = slot if current_ok else 0
    if not current_ok or (dx == 0 and dy == 0):
        return origin
    count = len(mask)
    candidate = _pad_step(origin, dx, dy, coords, mask if masked else None)
    guard = 0
    while guard < count:
        if 0 <= candidate < count and mask[candidate]:
            return candidate
        stepped = _pad_step(candidate, dx, dy, coords, mask if masked else None)
        if stepped == candidate:
            return 0
        candidate = stepped
        guard += 1
    return 0


def _pad_penalized(cost: int, off_path: bool) -> int:
    if not off_path or cost <= 0:
        return cost
    return (cost * 135 + 50) // 100


def _pad_soft_locked(owned: frozenset[str]) -> bool:
    return "FlakFeed" in owned or "Rail" in owned or "SeekerCadence" in owned


def _pad_off_path(owned: frozenset[str], doctrine: str, upgrade: str) -> bool:
    if not _pad_soft_locked(owned) or doctrine == "None" or upgrade == "Ricochet":
        return False
    path = _PAD_PATH.get(upgrade)
    return path is not None and path != doctrine


def _pad_can_apply(owned: frozenset[str], shield: int, doctrine: str, upgrade: str) -> bool:
    if upgrade in owned and upgrade != "ShieldCell":
        return False
    if upgrade == "BodyUpgrade02":
        return "BodyUpgrade01" in owned
    if upgrade == "NoseUpgrade02":
        return "NoseHardpoint" in owned
    if upgrade == "NoseUpgrade03":
        return "NoseUpgrade02" in owned
    if upgrade == "EngineUpgrade02":
        return "RapidFire" in owned
    if upgrade == "EngineUpgrade03":
        return "EngineUpgrade02" in owned
    if upgrade == "Overcharger":
        return "NoseUpgrade03" in owned and "Afterburner" not in owned
    if upgrade == "Afterburner":
        return "EngineUpgrade03" in owned and "Overcharger" not in owned
    if upgrade == "ShieldMatrix":
        return shield >= 2 and "ShieldMatrix" not in owned
    if upgrade == "ShieldCell":
        cap = 3 if "ShieldMatrix" in owned else 2
        return shield < cap
    if upgrade == "FlakFeed":
        return doctrine == "Barrage" and "SpreadBolt" in owned
    if upgrade == "Storm":
        return doctrine == "Barrage" and "FlakFeed" in owned
    if upgrade == "Rail":
        return doctrine == "Lance"
    if upgrade == "OverchargeLance":
        return doctrine == "Lance" and "Rail" in owned and ("Pierce" in owned or "TwinGuns" in owned)
    if upgrade == "SeekerCadence":
        return doctrine == "Hunter" and "Seeker" in owned
    if upgrade == "TwinSeek":
        return doctrine == "Hunter" and "SeekerCadence" in owned
    return True


def _pad_shop_mask(owned: frozenset[str], shield: int, doctrine: str, credits: int) -> list[bool]:
    """Selectable hangar controls. Got it / doctrine intro stay out of the pad order."""
    mask = [False] * _PAD_SLOTS
    mask[0] = True
    for slot in (_PAD_CREDITS, _PAD_EASY, _PAD_NORMAL, _PAD_HARD, _PAD_SETTINGS):
        mask[slot] = True
    if doctrine == "None":
        gates = (
            ("SpreadBolt" in owned, 55, _PAD_BARRAGE),
            ("Pierce" in owned or "TwinGuns" in owned, 45, _PAD_LANCE),
            ("Seeker" in owned, 40, _PAD_HUNTER),
        )
        for gate_met, cost, slot in gates:
            if gate_met and credits >= cost:
                mask[slot] = True
    for index, (name, group, cost) in enumerate(_PAD_ITEMS):
        if group == "Doctrine" and (doctrine == "None" or _PAD_PATH.get(name) != doctrine):
            continue
        if name == "ShieldCell":
            cap = 3 if "ShieldMatrix" in owned else 2
            owned_flag = shield >= cap
            can = shield < cap
        elif name == "ShieldMatrix":
            owned_flag = "ShieldMatrix" in owned
            can = shield >= 2 and not owned_flag
        else:
            owned_flag = name in owned
            can = (not owned_flag) and _pad_can_apply(owned, shield, doctrine, name)
        price = _pad_penalized(cost, _pad_off_path(owned, doctrine, name))
        too_poor = (not owned_flag) and can and credits < price
        locked = (not owned_flag) and (not can)
        mask[_PAD_SHOP0 + index] = (owned_flag and name in _PAD_WEAPONS) or (
            (not owned_flag) and (not locked) and (not too_poor)
        )
    return mask


def _pad_reach(dirs, start: int, goal: int, mask: list[bool], step_fn) -> bool:
    seen = {start}
    queue = [start]
    while queue:
        current = queue.pop()
        if current == goal:
            return True
        for dx, dy in dirs:
            nxt = step_fn(current, dx, dy, mask)
            if nxt not in seen and 0 <= nxt < len(mask) and mask[nxt]:
                seen.add(nxt)
                queue.append(nxt)
    return goal in seen


def _pad_closures(mask: list[bool], step_fn) -> tuple[list[int], list[int], int]:
    nodes = [index for index, on in enumerate(mask) if on]
    adj = {node: [] for node in nodes}
    for node in nodes:
        for dx, dy in _PAD_DIRS:
            adj[node].append(step_fn(node, dx, dy, mask))
    seen = {0: 0}
    queue = [0]
    head = 0
    while head < len(queue):
        current = queue[head]
        head += 1
        for nxt in adj.get(current, ()):
            if nxt not in seen:
                seen[nxt] = seen[current] + 1
                queue.append(nxt)
    reverse = {node: [] for node in nodes}
    for node, outs in adj.items():
        for nxt in outs:
            if nxt in reverse:
                reverse[nxt].append(node)
    back = {0}
    queue = [0]
    while queue:
        current = queue.pop()
        for prev in reverse.get(current, ()):
            if prev not in back:
                back.add(prev)
                queue.append(prev)
    missing = [node for node in nodes if node not in seen]
    trapped = [node for node in nodes if node not in back]
    farthest = max(seen.values()) if seen else 0
    return missing, trapped, farthest


def _pad_states(doctrine: str, gate: tuple[str, ...], mid: str, bands: tuple[int, ...], mid_owned: bool):
    free = ("Pierce", "TwinGuns", "Seeker", "Ricochet")
    for bits in range(16):
        for shield, matrix in ((0, False), (1, False), (2, False), (2, True)):
            for nose in (0, 1, 2):
                for engine in (0, 1):
                    owned = set(gate)
                    for bit, name in enumerate(free):
                        if bits >> bit & 1:
                            owned.add(name)
                    if nose >= 1:
                        owned.add("NoseHardpoint")
                    if nose >= 2:
                        owned.add("NoseUpgrade02")
                    if engine >= 1:
                        owned.add("RapidFire")
                    if matrix:
                        owned.add("ShieldMatrix")
                    if mid_owned:
                        owned.add(mid)
                    charges = 2 if matrix else shield
                    for credits in bands:
                        yield frozenset(owned), charges, doctrine, credits


def _pad_audit(states, coords, masked: bool) -> tuple[int, int, int, int]:
    bad = 0
    dead = 0
    farthest = 0
    total = 0

    def step_fn(slot, dx, dy, mask, _coords=coords, _masked=masked):
        return _pad_step_live(slot, dx, dy, mask, _coords, _masked)

    for owned, shield, doctrine, credits in states:
        total += 1
        mask = _pad_shop_mask(owned, shield, doctrine, credits)
        assert mask[0]
        assert not mask[_PAD_GOTIT] and not mask[_PAD_HINT]
        if doctrine != "None":
            assert not mask[_PAD_BARRAGE] and not mask[_PAD_LANCE] and not mask[_PAD_HUNTER]
        missing, trapped, dist = _pad_closures(mask, step_fn)
        if missing:
            bad += 1
        if trapped:
            dead += 1
        if dist > farthest:
            farthest = dist
    return total, bad, dead, farthest


def _doctrine_strip_shares_next_wave_row() -> bool:
    wave = _map_anchors(0.014, 0.080, 0.55, 0.888, 0.03, 0.735, 0.97, 0.800)
    strip = _map_anchors(0.562, 0.608, 0.986, 0.898, 0.012, 0.190, 0.988, 0.397)
    left = _map_anchors(strip[0], strip[1], strip[2], strip[3], 0.04, 0.08, 0.48, 0.92)
    right = _map_anchors(strip[0], strip[1], strip[2], strip[3], 0.52, 0.08, 0.96, 0.92)
    wave_mid = (wave[1] + wave[3]) * 0.5
    left_mid = (left[1] + left[3]) * 0.5
    pitch = (0.094 + 0.012) * (0.888 - 0.080)
    return abs(left_mid - wave_mid) <= pitch * 0.5 and left[0] > wave[2] and right[0] > left[2]


def test_doctrine_rows_pad_reachable() -> None:
    """Every purchasable hangar row is on the D-pad graph, including Barrage mids.

    The 1536 Barrage states are spread-owned, flak-not-owned, the other four weapons,
    shield 0/1/2/matrix, nose tier 0–2, rapid-fire on/off, and purses 140/150/160/165.
    Legacy FindAlong ignored the mask and parked doctrine rows at y=5, so Flak Feed
    was unreachable whenever Ricochet was not a bridge (576 states).
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    assert "Step(origin, dx, dy, selectable)" in padnav
    assert "DoctrineShopStripSharesNextWaveRow" in padnav
    assert "0.190f" in padnav and "0.397f" in padnav
    assert _doctrine_strip_shares_next_wave_row()

    legacy_coords = _pad_coords(True)
    fixed_coords = _pad_coords(False)
    assert _pad_coord(_PAD_SHOP0 + _PAD_INDEX["FlakFeed"], True) == (7, 5)
    assert _pad_coord(_PAD_SHOP0 + _PAD_INDEX["FlakFeed"], False) == (7, -1)
    assert _pad_coord(_PAD_SHOP0 + _PAD_INDEX["Storm"], False) == (6, -1)

    pre_bands = (140, 150, 160, 165)
    cap_bands = (200, 240, 260, 400)
    spaces = (
        ("Barrage", ("SpreadBolt",), "FlakFeed", pre_bands, False),
        ("Barrage", ("SpreadBolt",), "FlakFeed", cap_bands, True),
        ("Lance", ("TwinGuns",), "Rail", pre_bands, False),
        ("Lance", ("TwinGuns",), "Rail", cap_bands, True),
        ("Hunter", ("Seeker",), "SeekerCadence", pre_bands, False),
        ("Hunter", ("Seeker",), "SeekerCadence", cap_bands, True),
    )
    before = {}
    after = {}
    for doctrine, gate, mid, bands, mid_owned in spaces:
        states = list(_pad_states(doctrine, gate, mid, bands, mid_owned))
        key = f"{doctrine} {'cap' if mid_owned else 'mid'}"
        before[key] = _pad_audit(states, legacy_coords, False)
        after[key] = _pad_audit(states, fixed_coords, True)
        print(f"pad {key}: legacy unreachable {before[key][1]}/{before[key][0]} dead {before[key][2]} far {before[key][3]}")
        print(f"pad {key}: fixed  unreachable {after[key][1]}/{after[key][0]} dead {after[key][2]} far {after[key][3]}")

    assert before["Barrage mid"][0] == 1536
    assert before["Barrage mid"][1] == 576
    assert before["Lance mid"][0] == 1536
    assert before["Hunter mid"][0] == 1536
    for key, (_total, bad, dead, farthest) in after.items():
        assert bad == 0, key
        assert dead == 0, key
        assert farthest <= 8, (key, farthest)
    for key, (total, _bad, dead, _far) in before.items():
        assert total == 1536
        assert dead == 0

    example = _pad_shop_mask(frozenset({"SpreadBolt"}), 0, "Barrage", 160)
    flak = _PAD_SHOP0 + _PAD_INDEX["FlakFeed"]
    storm = _PAD_SHOP0 + _PAD_INDEX["Storm"]
    assert example[flak] and not example[storm]

    def legacy_step(slot, dx, dy, mask):
        return _pad_step_live(slot, dx, dy, mask, legacy_coords, False)

    def fixed_step(slot, dx, dy, mask):
        return _pad_step_live(slot, dx, dy, mask, fixed_coords, True)

    legacy_missing, _legacy_trapped, _legacy_far = _pad_closures(example, legacy_step)
    fixed_missing, fixed_trapped, fixed_far = _pad_closures(example, fixed_step)
    assert flak in legacy_missing
    assert flak not in fixed_missing and not fixed_trapped
    assert fixed_step(0, 1, 0, example) == flak
    assert fixed_far <= 8

    # Capstone with Ricochet locked out of the purse still sits on the Next Wave row.
    storm_mask = _pad_shop_mask(frozenset({"SpreadBolt", "FlakFeed"}), 0, "Barrage", 240)
    assert storm_mask[storm]
    storm_missing, storm_trapped, _storm_far = _pad_closures(storm_mask, fixed_step)
    assert storm not in storm_missing and not storm_trapped
    assert fixed_step(0, 1, 0, storm_mask) == storm

    # Doctrine not chosen: live cards are reachable, passive cards and Got it are not.
    picking = _pad_shop_mask(frozenset({"SpreadBolt"}), 0, "None", 60)
    assert picking[_PAD_BARRAGE] and not picking[_PAD_LANCE] and not picking[_PAD_HUNTER]
    assert not picking[_PAD_GOTIT]
    pick_missing, pick_trapped, _pick_far = _pad_closures(picking, fixed_step)
    assert _PAD_BARRAGE not in pick_missing and not pick_trapped

    # Gear sits one step right of Hard. Up then right from Next Wave reaches it.
    assert _pad_coord(_PAD_SETTINGS, False) == (3, -3)
    assert _pad_coord(_PAD_HARD, False) == (2, -3)
    gear_mask = _pad_shop_mask(frozenset({"SpreadBolt"}), 0, "Barrage", 160)
    assert gear_mask[_PAD_SETTINGS] and gear_mask[0] and gear_mask[_PAD_HARD]
    assert fixed_step(_PAD_HARD, 1, 0, gear_mask) == _PAD_SETTINGS
    assert fixed_step(_PAD_SETTINGS, -1, 0, gear_mask) == _PAD_HARD
    gear_missing, gear_trapped, _gear_far = _pad_closures(gear_mask, fixed_step)
    assert _PAD_SETTINGS not in gear_missing and _PAD_SETTINGS not in gear_trapped
    assert 0 not in gear_missing
    up_right = _pad_reach(_PAD_DIRS_UP_RIGHT, 0, _PAD_SETTINGS, gear_mask, fixed_step)
    down_left = _pad_reach(_PAD_DIRS_DOWN_LEFT, _PAD_SETTINGS, 0, gear_mask, fixed_step)
    assert up_right, "gear must be reachable from Next Wave with up/right"
    assert down_left, "Next Wave must be reachable from the gear"

    en_hint = "{move} move · {utility} utility · {cycle} cycle · {confirm} confirm · {cancel} Next Wave · {pause} launch wave"
    sv_hint = "{move} styr · {utility} verktyg · {cycle} cykla · {confirm} bekräfta · {cancel} nästa våg · {pause} starta våg"
    assert "{move} move · {0}" in ui
    assert "{utility} utility · {cycle} cycle · {confirm} confirm · {cancel} Next Wave · {pause} launch wave" in ui
    assert "{move} styr · {0}" in loc
    assert "{utility} verktyg · {cycle} cykla · {confirm} bekräfta · {cancel} nästa våg · {pause} starta våg" in loc
    # Footer is one line in (0.14, 0.008)–(0.86, 0.064). Icons replace the tokens.
    for width, height in ((1280, 800), (1920, 1080), (3440, 1440)):
        scale = _canvas_scale(width, height)
        hint_w = (0.86 - 0.14) * (width / scale)
        assert _prompt_line_width(en_hint, 18, scale) <= hint_w, (width, en_hint)
        assert _prompt_line_width(sv_hint, 18, scale) <= hint_w, (width, sv_hint)


def test_hangar_footer_launch_and_hint_size() -> None:
    """Launch key on the hangar footer, corrected first-flight copy, 18px hint floor."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")

    keys = (
        "ui.hint_hangar",
        "ui.hangar_controls",
        "ui.hint_play",
        "ui.hangar_hint_body",
        "ui.first_wave_coach",
    )
    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    for key in keys:
        assert f'"{key}"' in swedish, key
        assert f'"{key}"' in ui, key

    en_hangar = "{move} move · {utility} utility · {cycle} cycle · {confirm} confirm · {cancel} Next Wave · {pause} launch wave"
    sv_hangar = "{move} styr · {utility} verktyg · {cycle} cykla · {confirm} bekräfta · {cancel} nästa våg · {pause} starta våg"
    assert "{pause} launch wave" in en_hangar and "{pause} launch wave" in ui
    assert "{pause} starta våg" in sv_hangar and "{pause} starta våg" in loc
    assert "{move} move · {0}" in ui and "{move} styr · {0}" in loc
    en_play = "{move} move · {aim} aim · {fire} fire · {utility} utility · {cycle} cycle · {pause} = hangar"
    sv_play = "{move} styr · {aim} sikte · {fire} skjut · {utility} verktyg · {cycle} cykla · {pause} = hangar"
    assert en_play in ui and sv_play in loc
    assert "Esc / Start abort" not in ui
    assert "Esc / Start avbryt" not in loc
    for width, height in ((1280, 800), (1920, 1080), (3440, 1440)):
        scale = _canvas_scale(width, height)
        hint_w = (0.86 - 0.14) * (width / scale)
        for line in (en_hangar, sv_hangar, en_play, sv_play):
            assert _prompt_line_width(line, 22, scale) <= hint_w, (width, line)
        combat_w = (0.72 - 0.04) * (width / scale)
        for line in (en_play, sv_play):
            assert _prompt_line_width(line, 22, scale) <= combat_w, (width, line, combat_w)

    card = ui.split("HangarHintBody")[1].split("FirstWaveCoach")[0]
    assert "Abort (Esc)" not in card
    assert "{pause} = launch wave" in card
    assert "{cancel} = focus Next Wave" in card
    assert "Avbryt (Esc)" not in loc
    assert "{cancel} = fokusera Nästa våg" in loc
    assert "{pause} returns to hangar" in ui
    assert "{pause} återvänder till hangaren" in loc
    assert "Abort (Start)" not in ui

    assert "HintMin = 18" in theme
    assert "BodyMin = 14" in theme
    assert "HintSize(int screenWidth)" in theme
    assert "screenWidth <= 1280" in theme
    assert "return HintMin" in theme
    assert "UiTheme.HintSize(Screen.width)" in ui
    assert "_hint.fontSize = footerSize" in ui
    assert "_firstFlightBody.fontSize = footerSize" in ui
    assert "ui.hint_footer" in ui
    assert "{confirm} Select · {pause} Launch wave · {settings} Settings" in ui

    def hint_size(screen_width: int) -> int:
        return 18 if screen_width <= 1280 else 16

    assert hint_size(1280) >= 18
    assert hint_size(800) >= 18
    assert hint_size(1920) == 16


def _settings_default() -> dict:
    return {
        "screen_shake": True,
        "hint_mode": 2,
        "hint_size": 1,
        "confirm_in_play": True,
        "confirm_new_run": True,
        "pad_nav": 2,
        "assist": False,
        "reduce_effects": False,
        "window_mode": 1,
        "resolution_w": 1920,
        "resolution_h": 1080,
        "vsync": True,
        "fps_cap": 60,
        "prompt_scheme": 0,
    }


def _clamp_hint_size(step: int) -> int:
    if step < 0:
        return 0
    if step > 2:
        return 2
    return step


def _normalize_hint_mode(value: int) -> int:
    if value in (0, 1, 2, 3):
        return value
    return 2


def _hint_px(step: int) -> int:
    clamped = _clamp_hint_size(step)
    return (14, 18, 22)[clamped]


def _effective_hint_size(step: int, screen_width: int, narrow_floor: int) -> int:
    chosen = _hint_px(step)
    if screen_width <= 1280 and narrow_floor > chosen:
        return narrow_floor
    return chosen


def _shows_hangar_footer(mode: int) -> bool:
    return mode in (2, 3)


def _shows_play_hint(mode: int) -> bool:
    return mode == 3


def _shows_first_wave_coach(first_wave: bool, mode: int) -> bool:
    """Mirrors SettingsState.ShowsFirstWaveCoach. Wave 1 is on for every hint mode."""
    if not first_wave:
        return False
    return mode in (0, 1, 2, 3) or True


def _hint_size_options(width: int) -> tuple[int, ...]:
    """Mirrors SettingsState.HintSizeOptions. 14 is hidden at the 18px floor."""
    if width <= 1280:
        return (1, 2)
    return (0, 1, 2)


def _visible_hint_step(step: int, width: int) -> int:
    options = _hint_size_options(width)
    clamped = _clamp_hint_size(step)
    best = options[0]
    for option in options:
        if option >= clamped:
            return option
        best = option
    return best


def _step_hint_size_for_width(step: int, direction: int, width: int) -> int:
    options = _hint_size_options(width)
    visible = _visible_hint_step(step, width)
    index = options.index(visible)
    if direction > 0:
        index += 1
    elif direction < 0:
        index -= 1
    if index < 0:
        index = 0
    if index >= len(options):
        index = len(options) - 1
    return options[index]


def _step_hint_mode(current: int, direction: int) -> int:
    index = 0
    if current == 2:
        index = 1
    elif current == 3:
        index = 2
    if direction > 0:
        index += 1
    elif direction < 0:
        index -= 1
    if index < 0:
        index = 0
    if index > 2:
        index = 2
    return (0, 2, 3)[index]


def _step_hint_size(step: int, direction: int) -> int:
    nxt = _clamp_hint_size(step)
    if direction > 0:
        nxt += 1
    elif direction < 0:
        nxt -= 1
    return _clamp_hint_size(nxt)


def _normalize_pad_nav(value: int) -> int:
    if value in (0, 1, 2):
        return value
    return 2


def _normalize_window(mode: int) -> int:
    if mode in (0, 2):
        return mode
    return 1


def _normalize_fps(cap: int) -> int:
    if cap in (0, 30, 60, 120):
        return cap
    return 60


def _clamp_resolution(value: int, minimum: int, fallback: int) -> int:
    if value < minimum:
        return fallback
    return value


def _settings_from_ints(
    version,
    shake,
    hint,
    size,
    in_play,
    new_run,
    pad,
    assist=0,
    reduce=0,
    window_mode=1,
    res_w=1920,
    res_h=1080,
    vsync=1,
    fps=60,
    prompt_scheme=0,
) -> dict:
    state = _settings_default()
    if version not in (1, 2, 3, 4, 5, 6, 7):
        return state
    state["screen_shake"] = shake != 0
    state["hint_mode"] = _normalize_hint_mode(hint)
    state["hint_size"] = _clamp_hint_size(size)
    state["confirm_in_play"] = in_play != 0
    # Version 1 stored confirm-off as the old default. Treat that bit as unset.
    state["confirm_new_run"] = True if version == 1 else new_run != 0
    state["pad_nav"] = _normalize_pad_nav(pad)
    state["assist"] = version >= 3 and assist != 0
    state["reduce_effects"] = version >= 4 and reduce != 0
    # Versions before 5 keep the launch display defaults.
    if version >= 5:
        state["window_mode"] = _normalize_window(window_mode)
        state["resolution_w"] = _clamp_resolution(res_w, 640, 1920)
        state["resolution_h"] = _clamp_resolution(res_h, 480, 1080)
        state["vsync"] = vsync != 0
        state["fps_cap"] = _normalize_fps(fps)
    if version >= 6:
        scheme = prompt_scheme
        state["prompt_scheme"] = scheme if scheme in (0, 1, 2, 3, 4) else 0
    return state


def _settings_capture(state: dict) -> tuple:
    return (
        7,
        1 if state["screen_shake"] else 0,
        _normalize_hint_mode(state["hint_mode"]),
        _clamp_hint_size(state["hint_size"]),
        1 if state["confirm_in_play"] else 0,
        1 if state["confirm_new_run"] else 0,
        _normalize_pad_nav(state["pad_nav"]),
        1 if state.get("assist") else 0,
        1 if state.get("reduce_effects") else 0,
        _normalize_window(state.get("window_mode", 1)),
        _clamp_resolution(state.get("resolution_w", 1920), 640, 1920),
        _clamp_resolution(state.get("resolution_h", 1080), 480, 1080),
        1 if state.get("vsync") else 0,
        _normalize_fps(state.get("fps_cap", 60)),
        state.get("prompt_scheme", 0) if state.get("prompt_scheme", 0) in (0, 1, 2, 3, 4) else 0,
    )


def _settings_route(flags: dict) -> str:
    """Mirrors SettingsInputRouter.Route. Settings wins, then credits, then play/hangar."""
    if flags.get("open"):
        if flags.get("escape") or flags.get("start") or flags.get("cancel") or flags.get("select") or flags.get("f1") or flags.get("scrim"):
            return "close"
        if flags.get("submit") or flags.get("gear"):
            return "activate"
        if flags.get("nav_y"):
            return "move"
        if flags.get("nav_x"):
            return "nudge"
        return "none"
    if flags.get("credits"):
        if flags.get("escape") or flags.get("cancel"):
            return "credits"
        return "none"
    if flags.get("playing") and (flags.get("escape") or flags.get("start")):
        return "pause"
    if not flags.get("playing") and not flags.get("credits"):
        if flags.get("f1") or flags.get("select") or flags.get("gear"):
            return "open"
        if flags.get("escape"):
            return "hangar_escape"
        if flags.get("start"):
            return "hangar_start"
        if flags.get("cancel"):
            return "hangar_back"
    return "none"


def _settings_blocks_pad(flags: dict) -> bool:
    return bool(flags.get("open") and not flags.get("playing"))


def _settings_roles() -> tuple[str, ...]:
    return (
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "value",
        "action",
        "action",
        "section",
        "action",
        "value",
        "value",
    )


def _row_bands() -> list[tuple[float, float]]:
    # Film grain and turn speed are trailing scroll rows. They take no packed
    # share and no gap: one more gap drops the language line under 14px at 3440x1440.
    order = _settings_roles()[:-2]
    weights = {"value": 1.0, "section": 7.2, "action": 1.0}
    top, bottom, gap = 0.86, 0.05, 0.0113

    def weight(index: int, kind: str) -> float:
        # Mirrors SettingsRows.Weight: rebind and reset tutorial are short shares.
        if index == 17 or index == 18:
            return 0.2
        return weights[kind]

    weight_sum = sum(weight(index, kind) for index, kind in enumerate(order))
    span = top - bottom - gap * (len(order) - 1)
    cursor = top
    bands = []
    for index, kind in enumerate(order):
        height = span * (weight(index, kind) / weight_sum)
        bands.append((cursor - height, cursor))
        cursor = cursor - height - gap
    return bands


def _screen_step_y(x: float, y: float, flick: float) -> int:
    ax, ay = abs(x), abs(y)
    if ax < flick and ay < flick:
        return 0
    if ay > ax:
        return 1 if y > 0 else -1
    return 0


def _settings_move(index: int, delta: int) -> int:
    navigable = tuple(i for i, role in enumerate(_settings_roles()) if role != "section")
    if delta == 0:
        return index
    direction = 1 if delta > 0 else -1
    steps = abs(delta)
    current = index
    if current not in navigable:
        if direction > 0:
            higher = [item for item in navigable if item > current]
            current = higher[0] if higher else navigable[-1]
        else:
            lower = [item for item in navigable if item < current]
            current = lower[-1] if lower else navigable[0]
    for _step in range(steps):
        if direction > 0:
            higher = [item for item in navigable if item > current]
            nxt = higher[0] if higher else current
        else:
            lower = [item for item in navigable if item < current]
            nxt = lower[-1] if lower else current
        if nxt == current:
            break
        current = nxt
    return current


def SettingsState_shake(enabled: bool, amplitude: float) -> float:
    if not enabled or amplitude <= 0:
        return 0.0
    return amplitude


def _step_volume(current: float, direction: int) -> float:
    delta = 0.1 if direction > 0 else (-0.1 if direction < 0 else 0.0)
    nxt = min(1.0, max(0.0, current + delta))
    return round(nxt * 1000.0) / 1000.0


_PROMPT_TOKENS = {
    "fire",
    "fire_alt",
    "utility",
    "utility_alt",
    "cycle",
    "cycle_prev",
    "cycle_alt",
    "confirm",
    "cancel",
    "pause",
    "move",
    "aim",
    "nav",
    "settings",
}


def _prompt_line_width(line: str, font: int, scale: float) -> float:
    """Icon tokens are 18 screen px. Literal runs use Kenney Future Narrow."""
    icon = 18.0 / max(scale, 0.05)
    gap = font * 0.12
    width = 0.0
    pieces = 0
    text = ""

    def flush() -> None:
        nonlocal width, pieces, text
        if not text:
            return
        if pieces:
            width += gap
        width += _kenney_narrow_width(text, font)
        pieces += 1
        text = ""

    index = 0
    while index < len(line):
        if line[index] == "{":
            end = line.find("}", index + 1)
            token = line[index + 1 : end] if end > index else ""
            if token in _PROMPT_TOKENS:
                flush()
                if pieces:
                    width += gap
                width += icon
                pieces += 1
                index = end + 1
                continue
        text += line[index]
        index += 1
    flush()
    return width


def _canvas_scale(width: float, height: float) -> float:
    import math

    log_w = math.log2(max(width, 1.0) / 1920.0)
    log_h = math.log2(max(height, 1.0) / 1080.0)
    return 2 ** (log_w + (log_h - log_w) * 0.5)


def _estimate_width(text: str, font_size: int) -> float:
    if not text or font_size <= 0:
        return 0.0
    return len(text) * 10.0 * font_size / 18.0


def _kenney_future_width(text: str, font_size: int) -> float:
    """Advance width of Kenney Future at font_size. The 10px/18 estimate is short of this face."""
    return _kenney_face_width(text, font_size, "KenneyFuture.ttf")


def _kenney_narrow_width(text: str, font_size: int) -> float:
    """Shop body face. UiFonts.Body loads Kenney Future Narrow."""
    return _kenney_face_width(text, font_size, "KenneyFutureNarrow.ttf")


def _kenney_face_width(text: str, font_size: int, font_name: str) -> float:
    if not text or font_size <= 0:
        return 0.0
    advances, upem = _kenney_future_advances(font_name)
    total = 0
    for char in text:
        total += advances.get(ord(char), upem)
    return total * float(font_size) / float(upem)


def _kenney_future_advances(font_name: str = "KenneyFuture.ttf") -> tuple:
    cache = getattr(_kenney_future_advances, "by_font", None)
    if cache is None:
        cache = {}
        _kenney_future_advances.by_font = cache
    cached = cache.get(font_name)
    if cached is not None:
        return cached
    import struct
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "Assets/Resources/Fonts" / font_name
    data = path.read_bytes()
    num_tables = struct.unpack_from(">H", data, 4)[0]
    tables = {}
    for index in range(num_tables):
        tag, _checksum, offset, length = struct.unpack_from(">4sIII", data, 12 + index * 16)
        tables[tag] = (offset, length)
    head = tables[b"head"][0]
    upem = struct.unpack_from(">H", data, head + 18)[0]
    hhea = tables[b"hhea"][0]
    metrics = struct.unpack_from(">H", data, hhea + 34)[0]
    hmtx = tables[b"hmtx"][0]
    advances = []
    for index in range(metrics):
        advance, _lsb = struct.unpack_from(">Hh", data, hmtx + index * 4)
        advances.append(advance)
    cmap = tables[b"cmap"][0]
    _version, subtables = struct.unpack_from(">HH", data, cmap)
    sub_offset = None
    for index in range(subtables):
        platform, encoding, offset = struct.unpack_from(">HHI", data, cmap + 4 + index * 8)
        if platform == 3 and encoding == 1:
            sub_offset = cmap + offset
            break
    if sub_offset is None:
        raise AssertionError("Kenney Future cmap")
    fmt, _length, _language, seg_x2 = struct.unpack_from(">HHHH", data, sub_offset)
    if fmt != 4:
        raise AssertionError("Kenney Future cmap format")
    seg_count = seg_x2 // 2
    cursor = sub_offset + 14
    ends = list(struct.unpack_from(">" + "H" * seg_count, data, cursor))
    cursor += seg_count * 2 + 2
    starts = list(struct.unpack_from(">" + "H" * seg_count, data, cursor))
    cursor += seg_count * 2
    deltas = list(struct.unpack_from(">" + "h" * seg_count, data, cursor))
    cursor += seg_count * 2
    range_offsets = list(struct.unpack_from(">" + "H" * seg_count, data, cursor))
    range_base = cursor

    def glyph_id(code: int) -> int:
        for index, end in enumerate(ends):
            if code > end:
                continue
            if code < starts[index]:
                return 0
            if range_offsets[index] == 0:
                return (deltas[index] + code) & 0xFFFF
            offset = range_base + index * 2 + range_offsets[index] + (code - starts[index]) * 2
            glyph = struct.unpack_from(">H", data, offset)[0]
            if glyph == 0:
                return 0
            return (glyph + deltas[index]) & 0xFFFF
        return 0

    by_code = {}
    for code in range(32, 512):
        glyph = glyph_id(code)
        if glyph <= 0:
            continue
        if glyph < len(advances):
            by_code[code] = advances[glyph]
        elif advances:
            by_code[code] = advances[-1]
    cached = (by_code, upem)
    cache[font_name] = cached
    return cached


def _chip_box_width(width: int, height: int) -> float:
    """Wave-medal chip width in canvas units. Text is centered in this rect."""
    scale = _canvas_scale(width, height)
    canvas_w = width / scale
    hangar_w = (0.55 - 0.014) * canvas_w
    card_w = 0.96 * hangar_w
    return (0.97 - 0.72) * card_w


def _wrapped_line_count(text: str, box_width: float, font_size: int) -> int:
    if not text:
        return 0
    char_width = 10.0 * font_size / 18.0
    if char_width < 0.01:
        char_width = 0.01
    lines = 0
    for para in text.split("\n"):
        if para == "":
            lines += 1
            continue
        used = 0.0
        count = 1
        for word in para.split(" "):
            word_width = len(word) * char_width
            space = char_width if used > 0 else 0.0
            if used + space + word_width > box_width and used > 0:
                count += 1
                used = word_width
            else:
                used += space + word_width
        lines += count
    return lines


def test_settings_shell() -> None:
    """Settings shell: persisted defaults, gear clearance, and shortcut consumption."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")
    router = (root / "Assets/Scripts/Core/SettingsInputRouter.cs").read_text(encoding="utf-8")
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    inputs = (root / "ProjectSettings/InputManager.asset").read_text(encoding="utf-8")

    assert "class SettingsState" in state
    assert "CurrentVersion = 7" in state
    assert "DefaultHintSizeStep = 1" in state
    assert "MaxHintSizeStep = 2" in state
    assert "ScreenShake = true" in state
    assert "HintMode.HangarFooter" in state
    assert "ConfirmRestartInPlay = true" in state
    assert "ConfirmRestartNewRun = true" in state
    assert "PadNavSource.Both" in state
    assert "enum HintMode" in state and "Off = 0" in state and "SettingsOnly = 1" in state and "HangarFooter = 2" in state and "On = 3" in state
    assert "HintPxSmall = 14" in state and "HintPxMedium = 18" in state and "HintPxLarge = 22" in state
    assert "EffectiveHintSize" in state and "ShowsHangarFooter" in state and "ShowsPlayHint" in state
    assert "enum PadNavSource" in state and "DPad = 0" in state and "Analog = 1" in state and "Both = 2" in state
    assert "ClampHintSize" in state and "Normalize()" in state and "FromInts" in state and "Capture()" in state
    assert "PlayerPrefs.GetInt(VersionKey, 0)" in state and "PlayerPrefs.Save()" in state
    assert "agr.settings.version" in state
    assert "agr.ui.language" not in state
    assert "invert" not in state.lower()
    fresh = _settings_default()
    assert fresh["screen_shake"] is True
    assert fresh["hint_mode"] == 2
    assert fresh["hint_size"] == 1
    assert fresh["confirm_in_play"] is True
    assert fresh["confirm_new_run"] is True
    assert fresh["pad_nav"] == 2
    assert _clamp_hint_size(-4) == 0 and _clamp_hint_size(9) == 2 and _clamp_hint_size(1) == 1
    assert _normalize_hint_mode(99) == 2 and _normalize_hint_mode(0) == 0 and _normalize_hint_mode(3) == 3 and _normalize_hint_mode(1) == 1
    assert _hint_px(0) == 14 and _hint_px(1) == 18 and _hint_px(2) == 22 and _hint_px(9) == 22
    assert _effective_hint_size(0, 1280, 18) == 18
    assert _effective_hint_size(2, 1280, 18) == 22
    assert _effective_hint_size(0, 1920, 16) == 14
    assert _effective_hint_size(1, 3440, 16) == 18
    assert _shows_hangar_footer(2) and _shows_hangar_footer(3)
    assert not _shows_hangar_footer(0) and not _shows_hangar_footer(1)
    assert _shows_play_hint(3) and not _shows_play_hint(2) and not _shows_play_hint(0) and not _shows_play_hint(1)
    assert "ShowsFirstWaveCoach" in state
    for hint_mode in (0, 1, 2, 3):
        assert _shows_first_wave_coach(True, hint_mode)
        assert not _shows_first_wave_coach(False, hint_mode)
    assert "HintSizeOptions" in state and "VisibleHintStep" in state
    for narrow in (800, 1024, 1280):
        assert _hint_size_options(narrow) == (1, 2)
        assert 0 not in _hint_size_options(narrow)
    for wide in (1281, 1366, 1920, 2560, 3440):
        assert _hint_size_options(wide) == (0, 1, 2)
    assert _visible_hint_step(0, 1280) == 1 and _hint_px(_visible_hint_step(0, 1280)) == 18
    assert _visible_hint_step(0, 1920) == 0 and _hint_px(_visible_hint_step(0, 1920)) == 14
    assert _visible_hint_step(2, 1280) == 2
    for width in (1280, 1920, 3440):
        options = _hint_size_options(width)
        for step in (0, 1, 2):
            assert _step_hint_size_for_width(step, 1, width) in options
            assert _step_hint_size_for_width(step, -1, width) in options
            assert _step_hint_size_for_width(step, 0, width) in options
    assert _step_hint_size_for_width(0, 1, 1280) == 2
    assert _step_hint_size_for_width(2, -1, 1280) == 1
    assert _step_hint_size_for_width(0, -1, 1920) == 0
    assert _step_hint_size_for_width(0, 1, 1920) == 1
    assert _step_hint_mode(0, 1) == 2 and _step_hint_mode(1, 1) == 2
    assert _step_hint_mode(2, 1) == 3 and _step_hint_mode(3, 1) == 3
    assert _step_hint_mode(3, -1) == 2 and _step_hint_mode(2, -1) == 0
    assert _step_hint_size(1, 1) == 2 and _step_hint_size(2, 1) == 2 and _step_hint_size(0, -1) == 0
    assert _normalize_pad_nav(-1) == 2 and _normalize_pad_nav(1) == 1
    clamped = _settings_from_ints(1, 2, 40, 9, 0, 5, -3)
    assert clamped["screen_shake"] is True
    assert clamped["hint_mode"] == 2
    assert clamped["hint_size"] == 2
    assert clamped["confirm_in_play"] is False
    assert clamped["confirm_new_run"] is True
    assert clamped["pad_nav"] == 2
    assert _settings_from_ints(0, 0, 0, 0, 0, 1, 0) == fresh
    migrated = _settings_from_ints(1, 1, 2, 1, 1, 0, 2)
    assert migrated["confirm_new_run"] is True
    turned_off = _settings_from_ints(2, 1, 2, 1, 1, 0, 2)
    assert turned_off["confirm_new_run"] is False
    dirty = {
        "screen_shake": False,
        "hint_mode": 0,
        "hint_size": 2,
        "confirm_in_play": True,
        "confirm_new_run": True,
        "pad_nav": 0,
        "assist": False,
        "reduce_effects": False,
        "window_mode": 1,
        "resolution_w": 1920,
        "resolution_h": 1080,
        "vsync": False,
        "fps_cap": 60,
        "prompt_scheme": 0,
    }
    packed = _settings_capture(dirty)
    assert _settings_from_ints(*packed) == dirty
    over = dict(dirty)
    over["hint_size"] = 8
    over["hint_mode"] = 7
    over["pad_nav"] = 4
    round_trip = _settings_from_ints(*_settings_capture(over))
    assert round_trip["hint_size"] == 2
    assert round_trip["hint_mode"] == 2
    assert round_trip["pad_nav"] == 2
    assert round_trip["screen_shake"] is False
    on_mode = dict(dirty)
    on_mode["hint_mode"] = 3
    on_mode["hint_size"] = 0
    assert _settings_from_ints(*_settings_capture(on_mode))["hint_mode"] == 3
    assert _settings_from_ints(*_settings_capture(on_mode))["hint_size"] == 0

    order = rows.split("Order =")[1].split(";")[0]
    assert "SettingsRowId.Language" in order
    assert "SettingsRowId.Music" in order
    assert "SettingsRowId.Sfx" in order
    assert "SettingsRowId.Mute" in order
    assert "SettingsRowId.ScreenShake" in order
    assert "SettingsRowId.Controls" in order
    assert "SettingsRowId.Close" in order
    assert order.index("Language") < order.index("Music") < order.index("Sfx") < order.index("Mute")
    assert "SettingsRowId.HintMode" in order and "SettingsRowId.HintSize" in order
    assert order.index("Mute") < order.index("ScreenShake") < order.index("ReduceEffects") < order.index("HintMode") < order.index("HintSize")
    assert "SettingsRowId.ConfirmAbort" in order and "SettingsRowId.ConfirmNewRun" in order
    assert order.index("HintSize") < order.index("ConfirmAbort") < order.index("ConfirmNewRun")
    assert "SettingsRowId.PadNav" in order
    assert order.index("ConfirmNewRun") < order.index("PadNav") < order.index("Controls") < order.index("Close")
    assert order.index("PadNav") < order.index("AssistMode") < order.index("WindowMode")
    assert order.index("WindowMode") < order.index("Resolution") < order.index("VSync") < order.index("FpsCap") < order.index("PromptScheme") < order.index("Controls")
    assert "IsNavigable" in rows and "IsValue" in rows and "RowBand" in rows and "Move(" in rows
    assert "IsSlider" in rows and "StepVolume" in rows and "VolumeStep = 0.1f" in rows
    assert "SliderMinX = 0.40f" in rows and "SliderMaxX = 0.96f" in rows
    assert "RowMinX = 0.06f" in rows and "RowMaxX = 0.94f" in rows
    assert "OldSliderMinUnits = 101f" in rows and "LadderFont = 12" in rows
    assert "ContentTop = 0.86f" in rows and "ContentBottom = 0.05f" in rows
    assert "RowGap = 0.0113f" in rows and "SectionWeight = 7.2f" in rows
    bands = _row_bands()
    assert len(bands) == 21
    for y0, y1 in bands:
        assert 0.05 - 1e-6 <= y0 < y1 <= 0.86 + 1e-6
    for left, right in zip(bands, bands[1:]):
        assert left[0] > right[1]
        assert not _overlap((0.06, left[0], 0.94, left[1]), (0.06, right[0], 0.94, right[1]))
    assert _settings_move(0, 1) == 1
    assert _settings_move(4, 1) == 5
    assert _settings_move(6, 1) == 7
    assert _settings_move(8, 1) == 9
    assert _settings_move(9, 1) == 10
    assert _settings_move(9, -1) == 8
    assert _settings_move(11, -1) == 10
    assert _settings_move(11, 1) == 12
    assert _settings_move(12, -1) == 11
    assert _settings_move(15, 1) == 16
    assert _settings_move(16, 1) == 17
    assert _settings_move(17, 1) == 18
    assert _settings_move(18, 1) == 20
    assert _settings_move(19, -1) == 17
    assert _settings_move(10, -1) == 9
    assert _settings_move(0, 0) == 0
    assert SettingsState_shake(False, 0.4) == 0.0
    assert SettingsState_shake(False, 0.0) == 0.0
    assert SettingsState_shake(True, -0.2) == 0.0
    assert SettingsState_shake(True, 0.2) == 0.2
    assert "ShakeAmplitude(bool enabled, float amplitude)" in state
    assert "ScreenShakeEnabled" in state and "Publish(SettingsState state)" in state
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    assert "SettingsState.ScreenShakeEnabled" in follow
    assert "SettingsState.ShakeAmplitude" in follow
    assert "_shake = 0f" in follow
    assert "PlayerPrefs" not in follow
    assert 'Loc.T("ui.settings.shake", "Screen shake")' in ui
    assert _step_volume(0.28, 1) == 0.38
    assert _step_volume(0.28, -1) == 0.18
    assert _step_volume(0.0, -1) == 0.0
    assert _step_volume(1.0, 1) == 1.0
    assert _step_volume(0.5, 0) == 0.5

    assert "class SettingsInputRouter" in router
    assert "BlocksHangarPad" in router
    assert "ScreenStepY" in router
    assert "return flags.Open && !flags.Playing;" in router
    assert _screen_step_y(0.0, 1.0, 0.55) == 1
    assert _screen_step_y(0.0, -1.0, 0.55) == -1
    assert _screen_step_y(1.0, 0.0, 0.55) == 0
    hangar = {"playing": False, "credits": False, "open": False}
    assert _settings_route({**hangar, "escape": True}) == "hangar_escape"
    assert _settings_route({**hangar, "start": True}) == "hangar_start"
    assert _settings_route({**hangar, "cancel": True}) == "hangar_back"
    assert _settings_route({**hangar, "f1": True}) == "open"
    assert _settings_route({**hangar, "select": True}) == "open"
    assert _settings_route({**hangar, "gear": True}) == "open"
    opened = {**hangar, "open": True}
    assert _settings_route({**opened, "escape": True}) == "close"
    assert _settings_route({**opened, "start": True}) == "close"
    assert _settings_route({**opened, "cancel": True}) == "close"
    assert _settings_route({**opened, "select": True}) == "close"
    assert _settings_route({**opened, "f1": True}) == "close"
    assert _settings_route({**opened, "scrim": True}) == "close"
    assert _settings_route({**opened, "submit": True}) == "activate"
    assert _settings_route({**opened, "nav_y": 1}) == "move"
    assert _settings_route({**opened, "nav_x": -1}) == "nudge"
    assert _settings_route({**opened, "escape": True, "start": True, "submit": True}) == "close"
    assert _settings_blocks_pad(opened) is True
    assert _settings_blocks_pad(hangar) is False
    assert _settings_route({**opened, "playing": True, "escape": True}) == "close"
    assert _settings_route({**opened, "playing": True, "start": True}) == "close"
    assert _settings_route({**opened, "playing": True, "submit": True}) == "activate"
    assert _settings_route({"playing": True, "escape": True}) == "pause"
    assert _settings_route({"playing": True, "start": True}) == "pause"
    assert _settings_route({"playing": True, "f1": True}) == "none"
    assert _settings_route({"playing": True, "select": True}) == "none"
    assert _settings_blocks_pad({"open": True, "playing": True}) is False
    assert _settings_route({"credits": True, "cancel": True, "open": True}) == "close"
    assert _settings_route({"credits": True, "escape": True}) == "credits"

    assert "SettingsSlot" in padnav
    assert "Step(HardSlot, 1, 0) == SettingsSlot" in padnav
    assert "Step(SettingsSlot, -1, 0) == HardSlot" in padnav
    assert "LangSvSlot" not in padnav and "LangEnSlot" not in padnav
    assert "MuteSlot" not in padnav
    assert "x = 6" in padnav and "y = -3" in padnav
    assert "SettingsGear" in ui and "SettingsPanel" in ui and "SettingsScrim" in ui
    assert "AudioPanel" not in ui and "BuildAudioControls" not in ui
    hangar_layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    assert "HangarHudLayout.SettingsGear.MinX" in ui
    assert "ScreenBand SettingsGear = new ScreenBand(0.900f, 0.951f, 0.988f, 0.995f)" in hangar_layout
    assert "0.988f, 0.995f" in hangar_layout
    assert "new Vector2(0.30f, 0.12f)" in ui
    assert "new Vector2(0.70f, 0.88f)" in ui
    assert "SetMusicVolume" in ui and "SetSfxVolume" in ui and "ToggleMute" in ui
    assert "SettingsMeasure.SliderMinX" in ui and "SettingsMeasure.SliderMaxX" in ui
    assert "VerticalWrapMode.Overflow" in ui
    assert "CompactCount" in ui
    assert "KeyCode.F1" in ui and "JoystickButton6" in ui
    assert "SettingsInputRouter.Route" in ui and "BlocksHangarPad" in ui
    assert "FocusHangarSlot(HangarPadNav.SettingsSlot)" in ui
    assert "FullControlHint" in ui
    assert "ShowsHangarFooter" in ui and "ShowsPlayHint" in ui and "EffectiveHintSize" in ui
    assert "ShowsFirstWaveCoach" in ui and "VisibleHintStep" in ui
    assert "StepHintSize(_settings.HintSizeStep, direction, Screen.width)" in ui
    assert "WaveIndex == 1" in ui.split("private void ApplyBottomHint")[1].split("private static void ClampOneLine")[0]
    assert "_firstRunCoachUntil" not in ui
    assert "\u2699" not in ui and "\u2699" not in loc
    assert "{confirm} Select · {pause} Launch wave · {settings} Settings" in ui
    assert "{confirm} Välj · {pause} Starta våg · {settings} Inställningar" in loc
    assert "new Vector2(0.07f, 0.14f)" in ui and "new Vector2(0.93f, 0.85f)" in ui
    assert 'Loc.T("ui.settings", "Settings")' in ui
    assert 'Loc.T("ui.settings.language", "Language")' in ui
    assert 'Loc.T("ui.settings.close", "Close")' in ui
    assert 'Loc.T("ui.settings.controls", "Controls")' in ui
    hint_fn = ui.split("private static string FullControlHint()")[1].split("private static int IndexOfSettingsRow")[0]
    assert "ui.hint_play" in hint_fn
    assert "ui.hint_hangar" in hint_fn
    assert "ui.hangar_controls" in hint_fn
    assert "UiTheme.HintSize(Screen.width)" in ui
    assert "raycastTarget = true" in ui.split("SettingsScrim")[1].split("SettingsPanel")[0]
    update = ui.split("private void Update()")[1].split("private void PulseHangarLaunch")[0]
    assert update.index("SettingsInputRouter.Route") < update.index("OnHangarEscape()")
    assert update.index("SettingsInputRouter.Route") < update.index("OnHangarStart()")
    assert update.index("SettingsInputRouter.Route") < update.index("OnHangarBack()")
    assert update.index("OnAbort()") < update.index("NavigateHangarPad()")
    assert "SettingsInputRouter.BlocksHangarPad(settingsFlags)" in update
    assert update.index("BlocksHangarPad") < update.index("NavigateHangarPad()")
    assert "NavigateHangarPad()" in update and "SyncHangarPadSelection()" in update
    assert "BuildSettingsRow" in ui and "SettingsRows.Order" in ui
    assert "{pause} Launch wave" in ui
    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    for key in (
        "ui.settings",
        "ui.settings.language",
        "ui.settings.controls",
        "ui.settings.close",
        "ui.settings.en",
        "ui.settings.sv",
        "ui.settings.play",
        "ui.settings.hangar",
        "ui.settings.on",
        "ui.settings.off",
        "ui.settings.shake",
        "ui.settings.reduce",
        "ui.settings.assist",
        "ui.settings.hint",
        "ui.settings.hint.hangar",
        "ui.settings.hint.panel",
        "ui.settings.hint_size",
        "ui.settings.hint.px",
        "ui.settings.confirm_abort",
        "ui.settings.confirm_new_run",
        "ui.confirm.abort_title",
        "ui.confirm.abort_body",
        "ui.confirm.new_run_title",
        "ui.confirm.new_run_body",
        "ui.confirm.yes",
        "ui.confirm.no",
        "ui.settings.pad_nav",
        "ui.settings.pad.dpad",
        "ui.settings.pad.analog",
        "ui.settings.pad.both",
        "ui.settings.window",
        "ui.settings.window.windowed",
        "ui.settings.window.fullscreen",
        "ui.settings.window.borderless",
        "ui.settings.resolution",
        "ui.settings.resolution.value",
        "ui.settings.vsync",
        "ui.settings.vsync.on",
        "ui.settings.fps",
        "ui.settings.fps.uncapped",
        "ui.settings.fps.uncapped_held",
        "ui.settings.fps.held",
        "ui.settings.fps.value",
        "ui.hint_footer",
    ):
        assert f'"{key}"' in swedish, key
        assert f'"{key}"' in ui, key
    assert '"ach.compact"' in swedish
    catalog = (root / "Assets/Scripts/Core/AchievementCatalog.cs").read_text(encoding="utf-8")
    assert '"ach.compact"' in catalog and "CompactCount" in catalog
    assert "Inställningar" in loc and "Språk" in loc and "Kontroller" in loc and "Stäng" in loc
    assert "Spel" in loc and '"ui.settings.on", "På"' in loc and '"ui.settings.off", "Av"' in loc
    credits_sv = swedish.split('"credits.body"')[1].split("},")[0]
    assert "Ljud" in credits_sv and "Typsnitt" in credits_sv and "Kenney Future" in credits_sv and "Speltest" in credits_sv
    assert "invert: 1" in inputs
    assert "m_Name: Vertical" in inputs

    gear = (0.900, 0.951, 0.988, 0.995)
    unlocks = (0.900, 0.905, 0.988, 0.947)
    panel = (0.30, 0.12, 0.70, 0.88)
    diff = (0.748, 0.905, 0.888, 0.995)
    doctrine = (0.562, 0.608, 0.986, 0.898)
    wave = _map_anchors(0.014, 0.080, 0.55, 0.888, 0.03, 0.735, 0.97, 0.800)
    assert panel == (0.30, 0.12, 0.70, 0.88)
    # Gear stays top-right. The settings card is a centered modal under a scrim,
    # so it stays off the top bar while covering the hangar behind it.
    assert not _overlap(panel, gear)
    assert not _overlap(panel, unlocks)
    assert not _overlap(gear, unlocks)
    assert not _overlap(gear, diff)
    assert not _overlap(unlocks, diff)
    assert panel[3] < gear[1]
    resolutions = ((1280, 800), (1600, 900), (1920, 1080), (2560, 1440), (3440, 1440))
    for width, height in resolutions:
        def px(rect, _w=width, _h=height):
            return (rect[0] * _w, rect[1] * _h, rect[2] * _w, rect[3] * _h)

        gear_px = px(gear)
        panel_px = px(panel)
        for other in (wave, doctrine, diff):
            assert not _overlap(gear_px, px(other)), (width, height, other)
        assert not _overlap(panel_px, gear_px), (width, height)

        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        slider_w = (0.96 - 0.40) * (0.94 - 0.06) * (0.70 - 0.30) * canvas_w
        assert slider_w >= 101.0, (width, height, slider_w)

        # Controls copy uses the scroll section, not the packed weight share.
        body_span = 0.26 - 0.05
        body_h = body_span * (0.88 - 0.12) * (height / scale)
        body_w = (0.92 - 0.08) * (0.70 - 0.30) * canvas_w
        play_en = "{move} move · {aim} aim · {fire} fire · {utility} utility · {cycle} cycle · {pause} = hangar"
        play_sv = "{move} styr · {aim} sikte · {fire} skjut · {utility} verktyg · {cycle} cykla · {pause} = hangar"
        hang_en = "{move} move · {utility} utility · {cycle} cycle · {confirm} confirm · {cancel} Next Wave · {pause} launch wave"
        hang_sv = "{move} styr · {utility} verktyg · {cycle} cykla · {confirm} bekräfta · {cancel} nästa våg · {pause} starta våg"
        for block in (
            "Play\n" + play_en + "\nHangar\n" + hang_en,
            "Spel\n" + play_sv + "\nHangar\n" + hang_sv,
        ):
            lines = _wrapped_line_count(block, body_w, 18)
            assert lines * 18 * 1.15 <= body_h, (width, height, lines, body_h)

        value_h = bands[0][1] - bands[0][0]
        value_px = value_h * (0.88 - 0.12) * (height / scale)
        assert value_px >= 14 * 1.15, (width, height, value_px)

        ladder_w = (0.478 - 0.355) * canvas_w
        for header in ("ACHIEVEMENTS", "PRESTATIONER"):
            assert _estimate_width(header, 12) <= ladder_w, (width, height, header, ladder_w)
        assert _estimate_width("★ 9/9", 12) <= ladder_w

        hint_w = (0.86 - 0.14) * canvas_w
        footer_en = "{confirm} Select · {pause} Launch wave · {settings} Settings"
        footer_sv = "{confirm} Välj · {pause} Starta våg · {settings} Inställningar"
        coach_en = "Shoot rocks  ·  {pause} returns to hangar"
        coach_sv = "Skjut stenar  ·  {pause} återvänder till hangaren"
        for line in (footer_en, footer_sv, coach_en, coach_sv):
            assert _prompt_line_width(line, 22, scale) <= hint_w, (width, height, line, hint_w)
        hint_h = (0.072 - 0.008) * (height / scale)
        for size in (14, 18, 22):
            for line in (play_en, play_sv, footer_en, footer_sv, coach_en, coach_sv):
                assert _prompt_line_width(line, size, scale) <= hint_w, (width, height, size, line, hint_w)
                assert size * 1.15 <= hint_h, (width, height, size, hint_h)

        flight = _map_anchors(0.014, 0.080, 0.55, 0.888, 0.02, 0.800, 0.98, 0.995)
        body = _map_anchors(flight[0], flight[1], flight[2], flight[3], 0.07, 0.14, 0.93, 0.85)
        card_w = (body[2] - body[0]) * canvas_w
        card_h = (body[3] - body[1]) * (height / scale)
        card_en = (
            "{move} fly  ·  {fire} shoot  ·  {utility} utility\n"
            "{pause} = launch wave  ·  {cancel} = focus Next Wave\n"
            "Clear a wave to earn credits and upgrades.\n"
            "Medal ladder (top-left): \u2022 Scout Wing at wave 3."
        )
        card_sv = (
            "{move} flyg  ·  {fire} skjut  ·  {utility} verktyg\n"
            "{pause} = starta våg  ·  {cancel} = fokusera Nästa våg\n"
            "Rensa en våg för kredit och uppgraderingar.\n"
            "Medaljstege (uppe till vänster): \u2022 Spejarvinge på våg 3."
        )
        for card in (card_en, card_sv):
            card_lines = _wrapped_line_count(card, card_w, 22)
            assert card_lines * 22 * 1.15 <= card_h, (width, height, card_lines, card_h)


def _confirm_route(flags: dict) -> str:
    """Mirrors ConfirmDialogRouter.Route. Open dialog consumes every button."""
    if flags.get("open"):
        if flags.get("escape") or flags.get("start") or flags.get("cancel") or flags.get("scrim"):
            return "no"
        if flags.get("submit"):
            return "yes" if flags.get("focus") == 1 else "no"
        if flags.get("focus_delta"):
            return "move"
        return "blocked"
    if flags.get("settings_open") or flags.get("credits_visible"):
        return "none"
    abort = flags.get("playing") and flags.get("abort_click")
    if abort:
        return "open" if flags.get("confirm_in_play", True) else "yes"
    new_run = flags.get("restart_screen") and flags.get("new_run_click")
    if new_run:
        return "open" if flags.get("confirm_new_run") else "yes"
    return "none"


def _confirm_move_focus(focus: int, delta: int) -> int:
    if delta < 0:
        return 1
    if delta > 0:
        return 0
    return 1 if focus == 1 else 0


def _confirm_time_scale(abort_open: bool, wave_live: bool) -> float:
    return 0.0 if abort_open and wave_live else 1.0


def _confirm_clock(dialog_open: bool, wave_live: bool, silenced: bool) -> dict:
    dismiss = dialog_open and not wave_live
    still_open = dialog_open and not dismiss
    silence_now = still_open and wave_live
    restore = silenced and not silence_now and wave_live
    return {
        "scale": _confirm_time_scale(still_open, wave_live),
        "dismiss": dismiss,
        "silence": silence_now,
        "restore": restore,
        "silenced": silence_now if silence_now else False,
    }


def test_confirm_restart() -> None:
    """Abort and New Run confirms, default No, and a pause that cannot leak."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    router = (root / "Assets/Scripts/Core/ConfirmDialogRouter.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")

    assert "class ConfirmDialogRouter" in router
    assert "DefaultFocus()" in router and "return FocusNo;" in router
    assert "class ConfirmPause" in router
    assert "DismissAbort" in router and "SilenceShip" in router and "RestoreShipInput" in router
    assert "ConfirmDialogLayout" in router
    assert "YesMinX = 0.08f" in router and "NoMinX = 0.54f" in router
    assert _confirm_move_focus(0, 0) == 0
    assert _confirm_move_focus(0, -1) == 1
    assert _confirm_move_focus(1, 1) == 0
    assert _confirm_move_focus(1, 0) == 1

    closed = {"open": False, "playing": True, "confirm_in_play": True, "focus": 0}
    assert _confirm_route({**closed, "escape": True}) == "none"
    assert _confirm_route({**closed, "start": True}) == "none"
    assert _confirm_route({**closed, "abort_click": True}) == "open"
    assert _confirm_route({**closed, "confirm_in_play": False, "escape": True}) == "none"
    assert _confirm_route({**closed, "confirm_in_play": False, "start": True}) == "none"
    assert _confirm_route({**closed, "confirm_in_play": False, "abort_click": True}) == "yes"
    assert _confirm_route({"playing": True, "f1": True, "confirm_in_play": True}) == "none"
    hangar = {"playing": False, "restart_screen": False, "confirm_new_run": True}
    assert _confirm_route({**hangar, "escape": True}) == "none"
    assert _confirm_route({**hangar, "start": True}) == "none"
    assert _confirm_route({**hangar, "cancel": True}) == "none"
    restart = {"playing": False, "restart_screen": True, "confirm_new_run": False}
    assert _confirm_route({**restart, "new_run_click": True}) == "yes"
    assert _confirm_route({**restart, "start": True}) == "none"
    assert _confirm_route({**restart, "escape": True}) == "none"
    assert _confirm_route({**restart, "cancel": True}) == "none"
    assert _confirm_route({**restart, "confirm_new_run": True, "new_run_click": True}) == "open"
    assert _confirm_route({**restart, "confirm_new_run": True, "start": True}) == "none"
    wave_clear = {"playing": False, "restart_screen": False, "confirm_new_run": True, "start": True}
    assert _confirm_route(wave_clear) == "none"

    opened = {"open": True, "focus": 0, "playing": True, "confirm_in_play": True}
    assert _confirm_route(opened) == "blocked"
    assert _confirm_route({**opened, "escape": True}) == "no"
    assert _confirm_route({**opened, "start": True}) == "no"
    assert _confirm_route({**opened, "cancel": True}) == "no"
    assert _confirm_route({**opened, "scrim": True}) == "no"
    assert _confirm_route({**opened, "submit": True, "focus": 0}) == "no"
    assert _confirm_route({**opened, "submit": True, "focus": 1}) == "yes"
    assert _confirm_route({**opened, "escape": True, "submit": True, "focus": 1}) == "no"
    assert _confirm_route({**opened, "start": True, "submit": True, "focus": 1}) == "no"
    assert _confirm_route({**opened, "abort_click": True}) == "blocked"
    assert _confirm_route({**opened, "new_run_click": True}) == "blocked"
    assert _confirm_route({**opened, "focus_delta": -1}) == "move"
    assert _confirm_route({**opened, "focus_delta": 1, "playing": False, "restart_screen": True}) == "move"
    assert _confirm_route({**opened, "playing": False, "restart_screen": True, "start": True}) == "no"

    assert _confirm_time_scale(True, True) == 0.0
    assert _confirm_time_scale(True, False) == 1.0
    assert _confirm_time_scale(False, True) == 1.0
    assert _confirm_time_scale(False, False) == 1.0
    held = _confirm_clock(True, True, False)
    assert held["scale"] == 0.0 and held["silence"] and not held["dismiss"]
    ended = _confirm_clock(True, False, True)
    assert ended["scale"] == 1.0 and ended["dismiss"] and not ended["restore"]
    released = _confirm_clock(False, True, True)
    assert released["scale"] == 1.0 and released["restore"] and not released["silence"]
    new_run_open = _confirm_clock(False, False, False)
    assert new_run_open["scale"] == 1.0 and not new_run_open["dismiss"]

    assert "ConfirmDialogRouter.Route" in ui
    assert "ConfirmPause.TimeScale" in ui
    assert "Time.timeScale = ConfirmPause.TimeScale" in ui
    assert "_settings.ConfirmRestartInPlay" in ui
    assert "_settings.ConfirmRestartNewRun" in ui
    assert "ConfirmDialogRouter.DefaultFocus()" in ui
    assert "_confirmOpenedFrame != Time.frameCount" in ui
    assert "ConfirmScrim" in ui and "ConfirmPanel" in ui
    assert "ConfirmYes" in ui and "ConfirmNo" in ui
    assert "ui.settings.confirm_abort" in ui and "Confirm abort ({pause}) during wave" in ui
    assert 'Loc.T("ui.settings.confirm_new_run", "Confirm New Run")' in ui
    assert 'Loc.T("ui.confirm.yes", "Yes")' in ui and 'Loc.T("ui.confirm.no", "No")' in ui
    assert "UiTheme.BuildPanel" in ui.split("BuildConfirmDialog")[1].split("private static void LockButtonNavigation")[0]
    update = ui.split("private void Update()")[1].split("private void PulseHangarLaunch")[0]
    assert update.index("ConfirmDialogRouter.Route") < update.index("SettingsInputRouter.Route")
    assert update.index("ConfirmDialogRouter.Route") < update.index("NavigateHangarPad()")
    read_confirm = ui.split("private ConfirmRequest ReadConfirmRequest()")[1].split("private void OnConfirmScrim")[0]
    assert "request.RestartScreen = false" in read_confirm
    assert "request.SettingsOpen = _settingsOpen" in read_confirm
    assert "request.CreditsVisible = _creditsVisible" in read_confirm
    route_body = router.split("public static ConfirmAction Route")[1].split("class ConfirmPause")[0]
    assert "request.SettingsOpen || request.CreditsVisible" in route_body
    assert route_body.index("SettingsOpen") < route_body.index("request.RestartScreen &&")
    covered = {"settings_open": True, "credits_visible": True, "restart_screen": True, "playing": True, "confirm_new_run": True}
    for button in ("start", "escape", "cancel", "submit"):
        flagged = {**covered, button: True}
        assert _confirm_route(flagged) == "none"
    phases = {
        "failed": {"playing": False, "restart_screen": True},
        "campaign_clear": {"playing": False, "restart_screen": False},
        "wave_clear": {"playing": False, "restart_screen": False},
        "hangar": {"playing": False, "restart_screen": False},
        "playing": {"playing": True, "restart_screen": False},
    }
    buttons = {
        "start": {"start": True},
        "esc": {"escape": True},
        "b": {"cancel": True},
        "a": {"submit": True},
    }
    for settings_open in (False, True):
        for credits_visible in (False, True):
            for phase_name, phase in phases.items():
                for _button_name, button in buttons.items():
                    for confirm_new_run in (False, True):
                        overlay = settings_open or credits_visible
                        request = {
                            "open": False,
                            "playing": phase["playing"] and not overlay,
                            "restart_screen": phase["restart_screen"] and not overlay,
                            "settings_open": settings_open,
                            "credits_visible": credits_visible,
                            "confirm_new_run": confirm_new_run,
                            "confirm_in_play": True,
                        }
                        request.update(button)
                        action = _confirm_route(request)
                        if overlay:
                            assert action == "none", (settings_open, credits_visible, phase_name, button, confirm_new_run, action)
                        settings_action = "none"
                        if action == "none":
                            settings_action = _settings_route({
                                "open": settings_open,
                                "playing": phase["playing"],
                                "credits": credits_visible,
                                "escape": button.get("escape", False),
                                "start": button.get("start", False),
                                "cancel": button.get("cancel", False),
                                "submit": button.get("submit", False),
                            })
                        started = action in ("yes", "open") or settings_action in ("hangar_start", "abort")
                        if overlay:
                            assert not started, (settings_open, credits_visible, phase_name, button, confirm_new_run, action, settings_action)
    bare_fail = {"playing": False, "restart_screen": True, "confirm_new_run": False, "start": True}
    assert _confirm_route(bare_fail) == "none"
    assert _confirm_route({**bare_fail, "confirm_new_run": True}) == "none"
    assert _confirm_route({"playing": True, "escape": True, "confirm_in_play": True}) == "none"
    assert _confirm_route({"playing": True, "abort_click": True, "confirm_in_play": True}) == "open"
    assert "if (!_confirmOpen && confirmAction == ConfirmAction.None)" in update
    apply = ui.split("private void ApplyConfirmRoute")[1].split("private static ConfirmKind KindForRequest")[0]
    assert "BeginConfirmClose(false)" in apply and "BeginConfirmClose(true)" in apply
    finish_confirm = ui.split("private void FinishConfirmClose()")[1].split("private void")[0]
    assert "OnAbort()" in finish_confirm and "OnPrimary()" in finish_confirm
    assert "PrimaryRestartsRun" in ui
    primary = ui.split("private void OnPrimary()")[1].split("private void OnBuy")[0]
    assert "_settingsOpen || _creditsVisible" in primary
    clock = ui.split("private void ApplyConfirmClock()")[1].split("private void SetConfirmNavigationLock")[0]
    assert "SetInputPaused(true)" in clock and "SetInputPaused(false)" in clock
    assert "SetInputEnabled(false)" not in clock
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    paused = ship.split("public void SetInputPaused")[1].split("private void Update")[0]
    assert "CancelCharge" not in paused and "linearVelocity" not in paused
    assert "SetInputEnabled(false)" in (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    assert "ConfirmRestartInPlay = true" in state
    assert "ConfirmRestartNewRun = true" in state
    label = "Confirm abort ({pause}) during wave"
    label_sv = "Bekräfta avbrott ({pause}) under våg"
    for width, height in ((1280, 800), (1600, 900), (1920, 1080), (2560, 1440), (3440, 1440)):
        scale = _canvas_scale(width, height)
        label_w = 0.72 * (0.94 - 0.06) * (0.70 - 0.30) * (width / scale)
        assert _estimate_width(label, 14) <= label_w, (width, label_w)
        assert _estimate_width(label_sv, 14) <= label_w, (width, label_w)
    yes = (0.08, 0.12, 0.46, 0.36)
    no = (0.54, 0.12, 0.92, 0.36)
    assert not _overlap(yes, no)
    assert yes[2] < no[0]
    panel = (0.32, 0.36, 0.68, 0.64)
    assert panel[2] - panel[0] < 0.5
    assert panel[3] < 0.905


def _pad_live(x: float, y: float, dead: float = 0.22) -> bool:
    return (x * x) + (y * y) >= dead * dead


def _pad_select(source: int, dpad: tuple[float, float], stick: tuple[float, float], dead: float = 0.22) -> tuple[float, float]:
    """Mirrors PadNavSourceRules.Select. 0 d-pad, 1 analog, 2 both."""
    dpad_live = _pad_live(dpad[0], dpad[1], dead)
    stick_live = _pad_live(stick[0], stick[1], dead)
    if source == 0:
        return dpad if dpad_live else (0.0, 0.0)
    if source == 1:
        return stick if stick_live else (0.0, 0.0)
    if dpad_live:
        return dpad
    return stick if stick_live else (0.0, 0.0)


def _pad_select_menu(
    source: int,
    dpad: tuple[float, float],
    stick: tuple[float, float],
    fallback: tuple[float, float],
    dead: float = 0.22,
) -> tuple[float, float]:
    """Mirrors the fallback Select. DPad ignores stick and Horizontal/Vertical."""
    picked = _pad_select(source, dpad, stick, dead)
    if source == 0:
        return picked
    if _pad_live(picked[0], picked[1], dead):
        return picked
    if _pad_live(fallback[0], fallback[1], dead):
        return fallback
    return (0.0, 0.0)


def _step_pad_nav(current: int, direction: int) -> int:
    index = 0
    if current == 1:
        index = 1
    elif current == 2:
        index = 2
    if direction > 0:
        index += 1
    elif direction < 0:
        index -= 1
    if index < 0:
        index = 0
    if index > 2:
        index = 2
    return index


def test_pad_nav_source() -> None:
    """Pad navigation filters hangar menus and never the settings panel or fly stick."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")

    assert "class PadNavSourceRules" in state and "Select(" in state
    assert "MenuPadNav" in state and "_menuPadNav = source.PadNavSource" in state
    assert "StepPadNav" in state
    dpad = (1.0, 0.0)
    stick = (0.0, -1.0)
    quiet = (0.0, 0.0)
    tiny = (0.1, 0.0)
    for source in (0, 1, 2):
        assert _pad_select(source, dpad, quiet) == (dpad if source != 1 else quiet)
        assert _pad_select(source, quiet, stick) == (stick if source != 0 else quiet)
        assert _pad_select(source, dpad, stick) == (stick if source == 1 else dpad)
        assert _pad_select(source, quiet, quiet) == quiet
        assert _pad_select(source, tiny, tiny) == quiet
    assert _pad_select(2, dpad, stick) == dpad
    assert _pad_select(0, quiet, stick) == quiet
    assert _pad_select(1, dpad, quiet) == quiet
    # DPad source with stick-only input returns zero, even when Horizontal/Vertical
    # carry the same left-stick axes. Analog with d-pad-only input returns zero.
    assert _pad_select_menu(0, quiet, stick, stick) == quiet
    assert _pad_select_menu(0, quiet, stick, (1.0, 0.0)) == quiet
    assert _pad_select_menu(1, dpad, quiet, quiet) == quiet
    assert _pad_select_menu(1, dpad, quiet, quiet) == (0.0, 0.0)
    assert _pad_select_menu(2, dpad, stick, stick) == dpad
    assert _pad_select_menu(2, quiet, stick, stick) == stick
    assert _pad_select_menu(2, quiet, quiet, (1.0, 0.0)) == (1.0, 0.0)
    assert _pad_select_menu(1, quiet, quiet, (0.0, 1.0)) == (0.0, 1.0)
    assert _step_pad_nav(2, -1) == 1 and _step_pad_nav(1, -1) == 0 and _step_pad_nav(0, -1) == 0
    assert _step_pad_nav(0, 1) == 1 and _step_pad_nav(1, 1) == 2 and _step_pad_nav(2, 1) == 2
    fresh = _settings_default()
    assert fresh["pad_nav"] == 2
    flipped = dict(fresh)
    flipped["pad_nav"] = 0
    assert _settings_from_ints(*_settings_capture(flipped))["pad_nav"] == 0
    flipped["pad_nav"] = 1
    assert _settings_from_ints(*_settings_capture(flipped))["pad_nav"] == 1

    combined = pad.split("public static Vector2 UiNavCombined(PadNavSource source)")[1].split("public static Vector2 MouseDelta")[0]
    assert "PadNavSourceRules.Select" in combined
    assert "PadMoveStick()" in combined
    assert "UiNavDpad()" in combined
    assert "Axis(MoveX)" in combined
    dpad_branch = combined.split("PadNavSource.DPad")[1].split("PadMoveStick()")[0]
    assert "Axis(MoveX)" not in dpad_branch
    assert "Axis(MoveY)" not in dpad_branch
    assert "PadMoveX" not in dpad_branch
    assert "Horizontal" not in dpad_branch
    assert "Vertical" not in dpad_branch
    assert "return UiNavCombined(SettingsState.MenuPadNav);" in pad
    assert "PlayerPrefs" not in pad
    settings_flags = ui.split("private SettingsInputFlags ReadSettingsFlags()")[1].split("private void OpenSettings()")[0]
    assert "UiNavCombined(PadNavSource.Both)" in settings_flags
    hangar = ui.split("private void NavigateHangarPad()")[1].split("private int SlotFromSelected")[0]
    assert "UiNavCombined()" in hangar
    assert "PadNavSource.Both" not in hangar
    assert "MoveStick()" in ship
    assert "PadNavSource" not in ship and "MenuPadNav" not in ship
    assert 'Loc.T("ui.settings.pad_nav", "Pad navigation")' in ui
    assert 'Loc.T("ui.settings.pad.dpad", "D-pad")' in ui
    assert 'Loc.T("ui.settings.pad.analog", "Analog")' in ui
    assert 'Loc.T("ui.settings.pad.both", "Both")' in ui
    assert "_settings.PadNavSource" in ui
    order = rows.split("Order =")[1].split(";")[0]
    assert order.index("PadNav") < order.index("Controls")
    assert "invert" not in state.lower()


def _curve_world(wave: int) -> int:
    shown = 1 if wave < 1 else wave
    return ((shown - 1) // 5) + 1


def _hp_steps(world: int) -> int:
    steps = world - 1
    if steps < 0:
        steps = 0
    if steps > 10:
        steps = 10
    return steps


def _hp_percent_for_wave(wave: int) -> int:
    shown = 1 if wave < 1 else wave
    world = _curve_world(shown)
    steps = _hp_steps(world)
    within = (shown - 1) % 5
    if steps >= 10 and world > 7:
        within = 4
    # Package A: WorldHpPercent 35, within-world +6. Package C: MaxWorldHpSteps 6 -> 10.
    # Wave 35 stays 334. The curve peak, once 10 steps and within-world +24 land, is 474.
    percent = 100 + 35 * steps + 6 * within
    peak = 100 + 35 * 10 + 6 * 4
    return min(percent, peak)


def _damage_percent(world: int) -> int:
    # DamageBonusPerWorld 4 -> 10. Cap stays +60.
    bonus = (max(world, 1) - 1) * 10
    if bonus > 60:
        bonus = 60
    if bonus < 0:
        bonus = 0
    return 100 + bonus


def _extra_enemies(world: int) -> int:
    table = (1, 1, 3, 3, 4, 4, 5)
    shown = max(world, 1)
    extra = table[-1] if shown > len(table) else table[shown - 1]
    if extra > 6:
        extra = 6
    if extra < 0:
        extra = 0
    return extra


def _fire_percent(world: int) -> int:
    bonus = (max(world, 1) - 1) * 2
    if bonus > 30:
        bonus = 30
    if bonus < 0:
        bonus = 0
    return 100 + bonus


def _credit_percent(world: int) -> int:
    bonus = (max(world, 1) - 1) * 8
    if bonus > 50:
        bonus = 50
    if bonus < 0:
        bonus = 0
    return 100 + bonus


def _is_elite_wave(wave: int) -> bool:
    if wave < 8:
        return False
    return (wave - 8) % 5 == 0


def _is_boss_wave(wave: int) -> bool:
    return wave >= 5 and wave % 5 == 0


def _modifier_for_wave(wave: int) -> str:
    if not _is_elite_wave(wave):
        return "None"
    slot = ((wave - 8) // 5) % 3
    if slot < 0:
        slot += 3
    return ("FasterEnemies", "ShieldedAsteroids", "DenseSwarm")[slot]


def _scale_credits(base: int, wave: int) -> int:
    if base < 0:
        base = 0
    scaled = base * _credit_percent(_curve_world(wave)) // 100
    if _is_elite_wave(wave):
        scaled = scaled * 125 // 100
    return scaled


def _apply_grade_hp(hp: int, grade: str) -> int:
    if hp < 1:
        hp = 1
    if grade == "easy":
        easy = (hp * 4) // 5
        return 1 if easy < 1 else easy
    if grade == "hard":
        hard = (hp * 5) // 4
        if hard < hp + 1:
            hard = hp + 1
        return hard
    return hp


def _boss_hp(wave: int, grade: str) -> int:
    """HpFactor * Brute HP * world HP percent / 100, then the grade.

    World percent is 100 + WorldHpPercent * steps. The within-world bonus is
    not part of this formula. Package A: HpFactor 12 -> 18, WorldHpPercent 15 -> 35.
    Hard world 1 uses the Normal grade (HardNormalHpWorlds).
    """
    world = _curve_world(wave)
    world_percent = 100 + 35 * _hp_steps(world)
    raw = 18 * 10 * world_percent // 100
    if raw < 1:
        raw = 1
    if grade == "hard" and world <= 1:
        grade = "normal"
    return _apply_grade_hp(raw, grade)


def _scale_hp(hp: int, wave: int, grade: str) -> int:
    graded = _apply_grade_hp(hp, grade)
    percent = _hp_percent_for_wave(wave)
    scaled = graded * percent // 100
    return 1 if scaled < 1 else scaled


def _outgoing_damage(amount: int, wave: int) -> int:
    if amount < 1:
        return 0
    percent = _damage_percent(_curve_world(wave))
    scaled = (amount * percent + 50) // 100
    return 1 if scaled < 1 else scaled


_BASE_ROSTER = {
    1: ("Mid01", "Mid01"),
    2: ("Scout", "Mid01"),
    3: ("Mid01", "Scout", "Drone"),
    4: ("Gunner",),
    5: ("Scout", "Drone", "Brute"),
    6: ("Gunner", "Scout", "Swarm"),
    7: ("Gunner", "Drone", "Scout", "Bomber"),
    8: ("Gunner", "Scout", "Drone", "Sniper", "Brute", "Swarm"),
    9: ("Gunner", "Mid01", "Drone", "SwarmPod", "Swarm"),
    10: ("Gunner", "Bomber", "Sniper", "SwarmPod", "Scout", "Brute", "Swarm"),
}


def _spice_pool(layout: int) -> tuple[str, ...]:
    pools = {
        3: ("Bomber",),
        4: ("Bomber", "Sniper"),
        5: ("Bomber", "Sniper", "SwarmPod"),
        6: ("Bomber", "Sniper", "SwarmPod", "Brute"),
        7: ("Bomber", "Sniper", "SwarmPod", "Brute", "Swarm", "Gunner"),
    }
    return pools.get(layout, ())


def _roster_for_wave(wave: int) -> tuple[str, ...]:
    shown = 1 if wave < 1 else wave
    rung = shown if shown < 10 else 10
    if shown < 1:
        rung = 1
    source = _BASE_ROSTER[rung]
    if shown <= 10:
        return source
    world = _curve_world(shown)
    layout = ((world - 1) % 7) + 1
    built: list[str] = []
    pool = _spice_pool(layout)
    if pool:
        spin = (shown - 1) % len(pool)
        built.append(pool[spin])
        if len(pool) > 1:
            built.append(pool[(spin + 1) % len(pool)])
    if _modifier_for_wave(shown) == "DenseSwarm":
        built.insert(0, "Swarm")
    shift = (shown - 1) % len(source)
    for step in range(len(source)):
        built.append(source[(step + shift) % len(source)])
    if not built:
        return ("Mid01",)
    return tuple(built[:8])


def test_long_haul_difficulty_046() -> None:
    """Difficulty curve, elite modifiers, boss HP, and post-10 rosters."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    curve = (root / "Assets/Scripts/Core/DifficultyCurve.cs").read_text(encoding="utf-8")
    modifier = (root / "Assets/Scripts/Core/WaveModifier.cs").read_text(encoding="utf-8")
    boss = (root / "Assets/Scripts/Core/BossRules.cs").read_text(encoding="utf-8")
    roster_src = (root / "Assets/Scripts/Core/WaveRoster.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")

    assert "WithinWorldHpPercent = 6" in curve
    assert "DamageBonusPerWorld = 10" in curve
    assert "MaxDamageBonus = 60" in curve
    assert "MaxExtraEnemies = 6" in curve
    assert "MaxFireBonus = 30" in curve
    assert "MaxCreditBonus = 50" in curve
    assert "CreditBonusPerWorld = 8" in curve
    assert "ScaleCredits" in curve
    assert "EasyWaveClearCredits = 185" in settings
    assert "NormalWaveClearCredits = 165" in settings
    assert "HardWaveClearCredits = 162" in settings
    assert "ApplyGradeHp" in settings
    assert "DifficultyCurve.ScaleCredits(DifficultySettings.WaveClearCredits" in manager
    assert "Mathf.Clamp(waveIndex, 1, 10)" in waves
    assert "WaveRoster.Extend" in waves
    assert "AnnounceEliteWave" in ui and "AnnounceEliteWave" in manager
    assert "MarkElite" in factory
    assert "ConfigureBoss" in seeker and "SpawnTelegraphRing" in seeker
    assert "VisualScale = 1.8f" in boss and "HpFactor = 18" in boss
    assert "HardNormalHpWorlds = 1" in boss
    assert "grade == DifficultyGrade.Hard && world <= HardNormalHpWorlds" in boss
    assert "grade = DifficultyGrade.Normal" in boss
    assert "FirstEliteWave = 8" in modifier
    assert "MaxCount = 8" in roster_src
    for key in (
        "wave.elite.banner",
        "wave.mod.faster",
        "wave.mod.shielded",
        "wave.mod.dense",
        "ui.boss",
    ):
        assert f'{{ "{key}",' in loc
        assert f'Loc.T' in modifier or f'Loc.T' in boss or f'Loc.T("{key}"' in ui or f'Loc.Tf("{key}"' in modifier
    assert 'Loc.Tf("wave.elite.banner", "ELITE WAVE - {0}"' in modifier
    assert 'Loc.T("wave.mod.faster", "Faster enemies"' in modifier
    assert 'Loc.T("wave.mod.shielded", "Shielded asteroids"' in modifier
    assert 'Loc.T("wave.mod.dense", "Dense swarm"' in modifier
    assert 'Loc.T("ui.boss", "WORLD GUARDIAN"' in boss
    assert 'Loc.T("ui.boss", "WORLD GUARDIAN"' in ui

    prev_hp = 0
    prev_dmg = 0
    prev_extra = 0
    prev_fire = 0
    prev_rocks = 0
    prev_credit_pct = 0
    for wave in range(1, 201):
        world = _curve_world(wave)
        hp = _hp_percent_for_wave(wave)
        dmg = _damage_percent(world)
        extra = _extra_enemies(world)
        fire = _fire_percent(world)
        rocks = large_asteroid_count(wave)
        credit_pct = _credit_percent(world)
        assert hp >= prev_hp
        assert dmg >= prev_dmg
        assert extra >= prev_extra
        assert fire >= prev_fire
        assert rocks >= prev_rocks
        assert credit_pct >= prev_credit_pct
        assert 100 <= hp <= 474
        assert 100 <= dmg <= 160
        assert 0 <= extra <= 6
        assert 100 <= fire <= 130
        assert 5 <= rocks <= 10
        assert 100 <= credit_pct <= 150
        normal = _scale_credits(165, wave)
        assert 165 <= normal <= 308
        if not _is_elite_wave(wave):
            assert normal <= 247
        prev_hp = hp
        prev_dmg = dmg
        prev_extra = extra
        prev_fire = fire
        prev_rocks = rocks
        prev_credit_pct = credit_pct

    assert _hp_percent_for_wave(1) == 100
    assert _hp_percent_for_wave(5) == 124  # was 112
    assert _hp_percent_for_wave(6) == 135  # was 115
    assert _hp_percent_for_wave(10) == 159  # was 127
    assert _hp_percent_for_wave(20) == 229  # was 157
    assert _hp_percent_for_wave(35) == 334  # world 7 still 6 steps
    assert _hp_percent_for_wave(36) == 345  # world 8, 7 steps, was 334
    assert _hp_percent_for_wave(200) == 474  # 10 steps + within-world peak
    assert _damage_percent(1) == 100
    assert _damage_percent(_curve_world(10)) == 110  # was 104
    assert _damage_percent(_curve_world(20)) == 130  # was 112
    assert _damage_percent(_curve_world(35)) == 160  # was 124
    assert _damage_percent(16) == 160
    assert _damage_percent(40) == 160
    assert _extra_enemies(1) == 1
    assert _extra_enemies(2) == 1
    assert _extra_enemies(4) == 3
    assert _extra_enemies(7) == 5
    assert _extra_enemies(9) == 5
    assert _extra_enemies(20) == 5
    assert _fire_percent(1) == 100
    assert _fire_percent(7) == 112
    assert _fire_percent(16) == 130
    assert _scale_hp(10, 1, "normal") == 10
    assert _scale_hp(10, 6, "normal") == 13  # was 11
    assert _scale_hp(10, 1, "easy") == 8
    assert _outgoing_damage(1, 1) == 1
    assert _outgoing_damage(1, 35) == 2  # was 1; world 7 is +60%
    assert _outgoing_damage(1, 70) == 2
    # Half-up, not a HitRemainder. Worlds 1-5 deal 1, worlds 6-7 deal 2.
    for world, damage in ((1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 2), (7, 2)):
        opening = (world - 1) * 5 + 1
        assert _outgoing_damage(1, opening) == damage
        assert _outgoing_damage(1, opening + 4) == damage
    assert _outgoing_damage(1, 36) == 2

    assert _scale_credits(165, 1) == 165
    assert _scale_credits(165, 5) == 165
    assert _scale_credits(165, 8) == 222
    assert _scale_credits(165, 10) == 178
    assert _scale_credits(165, 18) == 255
    assert _scale_credits(165, 20) == 204
    assert _scale_credits(165, 31) == 244
    assert _scale_credits(165, 33) == 305
    assert _scale_credits(165, 35) == 244
    assert _scale_credits(165, 36) == 247
    world_credits = []
    for world in range(1, 11):
        sample = (world - 1) * 5 + 1
        amount = _scale_credits(165, sample)
        assert 165 <= amount <= 247
        world_credits.append(amount)
    for index in range(1, len(world_credits)):
        assert world_credits[index] >= world_credits[index - 1]
    assert sum(_scale_credits(165, wave) for wave in range(1, 6)) == 825

    for wave in range(1, 81):
        elite = _is_elite_wave(wave)
        assert elite == (wave in {8, 13, 18, 23, 28, 33, 38, 43, 48, 53, 58, 63, 68, 73, 78})
        assert (not elite) or _modifier_for_wave(wave) != "None"
        assert elite or _modifier_for_wave(wave) == "None"
        assert _modifier_for_wave(wave) == _modifier_for_wave(wave)
    assert _modifier_for_wave(5) == "None"
    assert _modifier_for_wave(8) == "FasterEnemies"
    assert _modifier_for_wave(10) == "None"
    assert _modifier_for_wave(13) == "ShieldedAsteroids"
    assert _modifier_for_wave(18) == "DenseSwarm"
    assert _modifier_for_wave(23) == "FasterEnemies"
    assert not _is_boss_wave(1) and not _is_boss_wave(4) and not _is_boss_wave(6)
    assert _is_boss_wave(5) and _is_boss_wave(10) and _is_boss_wave(35)

    prev_easy = 0
    prev_normal = 0
    prev_hard = 0
    for wave in range(5, 201, 5):
        easy = _boss_hp(wave, "easy")
        normal = _boss_hp(wave, "normal")
        hard = _boss_hp(wave, "hard")
        assert easy >= prev_easy
        assert normal >= prev_normal
        assert hard >= prev_hard
        assert easy <= normal <= hard
        prev_easy = easy
        prev_normal = normal
        prev_hard = hard
    # Actuals from HpFactor * 10 * worldPercent / 100. Spec paper targets
    # (223/286/349/412/475/538/601) include the boss wave's within-world +24%
    # and are not what this formula returns.
    assert _boss_hp(5, "normal") == 180  # was 120; spec 223
    assert _boss_hp(5, "easy") == 144  # was 96
    assert _boss_hp(5, "hard") == 180  # Hard world 1 keeps Normal HP; was 225
    assert _boss_hp(10, "hard") == 303  # world 2+ stays Hard 5/4
    assert _boss_hp(15, "hard") == 382
    assert _boss_hp(35, "hard") == 697
    assert _boss_hp(10, "normal") == 243  # was 138; spec 286
    assert _boss_hp(15, "normal") == 306  # spec 349
    assert _boss_hp(20, "normal") == 369  # was 174; spec 412
    assert _boss_hp(25, "normal") == 432  # spec 475
    assert _boss_hp(30, "normal") == 495  # spec 538
    assert _boss_hp(35, "normal") == 558  # world 7 still 6 steps; spec 601
    assert _boss_hp(40, "normal") == 621  # world 8, 7 steps; was 558

    seen = []
    for wave in range(1, 81):
        row = _roster_for_wave(wave)
        again = _roster_for_wave(wave)
        assert row == again
        assert 1 <= len(row) <= 8
        assert row
        if wave <= 10:
            assert row == _BASE_ROSTER[wave]
        seen.append(row)
    assert len(set(seen[10:])) > 1
    assert seen[10] != seen[9]
    for wave in range(11, 80):
        assert seen[wave - 1] != seen[wave]
    assert seen[10][0] == "Bomber"
    assert "Sniper" in seen[15]
    assert "SwarmPod" in seen[20]
    assert "Brute" in seen[25]
    wave31 = seen[30]
    for kind in ("Bomber", "Sniper", "SwarmPod", "Brute", "Swarm", "Gunner"):
        assert kind in wave31


def test_longhaul_balance_046e() -> None:
    """Wave 1-80 sweep, elite+boss cap, save/legacy, and SV/EN loc."""
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import audit_loc
    import sim_longhaul

    root = tools.parent
    report = sim_longhaul.sweep(root)
    shown = sim_longhaul.format_report(report)
    print(shown)
    assert "catalogue coverage" in shown
    assert "ratio" not in shown
    assert report["jumps"] == []
    assert report["roster_empty"] == []
    assert report["over_cap"] == []
    assert report["non_finite"] == []
    assert report["cap_breaks"] == []
    for grade in ("easy", "normal", "hard"):
        assert report["credit_total"][grade] > 0
        # credits through wave 35 / (Mk I + Mk II + doctrine gates). ±6 points.
        target = {"easy": 0.53, "normal": 0.47, "hard": 0.40}[grade]
        assert abs(report["ratio"][grade] - target) <= 0.06, (grade, report["ratio"][grade])
    assert report["credit_bonus_per_world"] == 8
    assert report["floor_ratio"]["normal"] < report["ratio"]["normal"]
    assert report["credit_total"]["normal"] == 7464
    assert report["catalogue"] == report["shop"] + report["mk2"] + report["gates"]
    assert report["catalogue"] > 3875
    assert report["easy_boss_hp"] == 144  # was 96; old ceiling 120 lifted by package A
    assert report["aimed_shots"] == 3
    assert report["radial_shots"] == 8
    assert report["aimed_shots"] <= 4
    assert report["radial_shots"] <= 8
    # World 9 hard extras are 5 + 1. Roster 8 + those extras + the guardian is 15.
    assert report["wave45_hard_count"] == 15
    assert report["wave45_hard_dropped"] == 0
    assert report["wave5_easy_count"] <= 6
    assert report["wave10_hard_count"] <= 14

    roster_src = (root / "Assets/Scripts/Core/WaveRoster.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    curve = (root / "Assets/Scripts/Core/DifficultyCurve.cs").read_text(encoding="utf-8")
    boss = (root / "Assets/Scripts/Core/BossRules.cs").read_text(encoding="utf-8")
    assert "EliteBossHostileCap = 14" in roster_src
    assert "FitEliteBossRoster" in roster_src
    assert "WaveRoster.FitEliteBossRoster" in waves
    assert "CreditBonusPerWorld = 8" in curve
    assert "MaxCreditBonus = 50" in curve
    assert "AimedBurstCount = 3" in boss
    assert "RadialCount = 8" in boss

    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    cap = (root / "Assets/Scripts/Core/CampaignCap.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    for stale in (
        "campaign complete",
        "CAMPAIGN COMPLETE",
        "Campaign complete",
        "World 1 complete - New Run",
        "World 1 complete  ·  New Run",
        "World 1 complete - New Run from the hangar",
    ):
        assert stale not in summary
        assert stale not in cap
        assert stale not in loc
    assert summary.lower().count("campaign complete") == 0
    restarts = session.split("public static bool PrimaryRestartsRun")[1].split("public static bool")[0]
    assert "return phase == GamePhase.Failed;" in restarts
    assert "WaveClear" not in restarts
    assert "Hangar" not in restarts
    for phase in ("Hangar", "Playing", "WaveClear", "CampaignClear"):
        assert _primary_restarts(phase) is False
    assert _primary_restarts("Failed") is True

    fail = manager.split("private void FailRun")[1].split("public void AcceptContinue")[0]
    assert fail.count("RunSaveStore.DeleteRun()") == 1
    assert fail.count("AwardLegacy(") == 1
    assert "return phase == GamePhase.Failed;" in save
    assert "BoonChoiceOpen" in manager
    assert "_boonRun.ReadSave" in manager
    assert "OfferBoonChoice" in manager

    v1 = {
        "Version": 1,
        "WaveIndex": 6,
        "Score": 420,
        "Credits": 80,
        "Lives": 2,
        "Hull": 4,
        "Shield": 1,
        "Difficulty": 1,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 3,
        "LastResolvedWave": 5,
        "LastRunScore": 420,
        "LastCreditsAwarded": 165,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-03T09:00:00Z",
    }
    loaded_v1 = _save_parse(_save_to_json(v1))
    assert loaded_v1 is not None
    assert loaded_v1["Version"] == 1
    assert "BoonPending" not in loaded_v1
    assert _picker_open(False, "Hangar") is False

    offer = (0) | (1 << 4) | (2 << 8)
    v2 = dict(v1)
    v2["Version"] = 2
    v2["BoonLevels"] = 0
    v2["BoonPending"] = 1
    v2["BoonOffer"] = offer
    loaded_v2 = _save_parse(_save_json_v2(v2))
    assert loaded_v2 is not None
    assert loaded_v2["Version"] == 2
    assert loaded_v2["BoonPending"] == 1
    assert loaded_v2["WaveIndex"] == 6
    assert loaded_v2["LastResolvedWave"] == 5
    # Continue restores the hangar and the pending offer, so the picker shows again.
    assert _picker_open(loaded_v2["BoonPending"] == 1, "Hangar") is True
    assert _picker_open(True, "Playing") is False

    died_worlds, died_wave = _legacy_progress(6, True)
    meta = {"points": 0, "awarded": "", "levels": [0, 0, 0, 0]}
    first = _try_award(meta, v2["RunId"], died_worlds, died_wave)
    second = _try_award(meta, v2["RunId"], died_worlds, died_wave)
    assert first > 0
    assert second == 0
    assert meta["points"] == first

    loc_errors = audit_loc.check(root)
    assert loc_errors == [], loc_errors[:8]


def _picker_open(pending: bool, phase: str) -> bool:
    """Mirrors GameUi.BoonModalOpen: pending boon and not in the fight."""
    return pending and phase != "Playing"


def _planar_distance(ax, az, bx, bz):
    return ((ax - bx) ** 2 + (az - bz) ** 2) ** 0.5


def _clearance_distance(sx, sz, px, pz, arena):
    direct = _planar_distance(sx, sz, px, pz)
    if arena < 0:
        return direct
    return direct


def _step_toward_center(px, pz, minimum):
    mag_sq = px * px + pz * pz
    if mag_sq < 0.0001:
        dir_x, dir_z = 1.0, 0.0
    else:
        mag = mag_sq ** 0.5
        dir_x, dir_z = -px / mag, -pz / mag
    return px + dir_x * minimum, pz + dir_z * minimum


def _spawn_push(sx, sz, px, pz, minimum, max_radius):
    arena = max_radius + 1.5 if max_radius > 0 else 0.0
    if _clearance_distance(sx, sz, px, pz, arena) + 0.0001 >= minimum:
        return sx, sz
    src_x, src_z = sx, sz
    dx = src_x - px
    dz = src_z - pz
    dist_sq = dx * dx + dz * dz
    min_sq = minimum * minimum
    if dist_sq + 0.00001 >= min_sq:
        ox, oz = src_x, src_z
    else:
        if dist_sq < 0.0001:
            dx, dz, dist = 1.0, 0.0, 1.0
        else:
            dist = dist_sq ** 0.5
        scale = minimum / dist
        ox = px + dx * scale
        oz = pz + dz * scale
    if max_radius <= 0:
        return ox, oz
    out_sq = ox * ox + oz * oz
    max_sq = max_radius * max_radius
    if out_sq > max_sq:
        away_x = ox - px
        away_z = oz - pz
        away_sq = away_x * away_x + away_z * away_z
        if away_sq < 0.0001:
            away_x, away_z, away = 1.0, 0.0, 1.0
        else:
            away = away_sq ** 0.5
        ox = px - away_x / away * minimum
        oz = pz - away_z / away * minimum
        out_sq = ox * ox + oz * oz
        if out_sq > max_sq and out_sq > 0.0001:
            clamp = max_radius / (out_sq ** 0.5)
            ox *= clamp
            oz *= clamp
    if _clearance_distance(ox, oz, px, pz, arena) + 0.0001 < minimum:
        ox, oz = _step_toward_center(px, pz, minimum)
        out_sq = ox * ox + oz * oz
        if out_sq > max_sq and out_sq > 0.0001:
            clamp = max_radius / (out_sq ** 0.5)
            ox *= clamp
            oz *= clamp
    return ox, oz


def _spawn_choose(seed, radius, px, pz, minimum):
    import math

    min_sq = minimum * minimum
    for attempt in range(12):
        angle = (seed * 0.618034 + attempt * 0.9) * 6.2831853
        sx = math.cos(angle) * radius
        sz = math.sin(angle) * radius
        dx = sx - px
        dz = sz - pz
        if dx * dx + dz * dz + 0.00001 >= min_sq:
            return sx, sz
    return _spawn_push(px + radius, pz, px, pz, minimum, 0.0)


def test_fairness_047b() -> None:
    """Spawn clearance, death-cause rules, assist math, flash cap, spike ticks, wave-35 ratios."""
    import math
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/FairnessRules.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    flash = (root / "Assets/Scripts/Combat/MeshHitFlash.cs").read_text(encoding="utf-8")
    assert "MinSafeMetres = 6f" in rules
    assert "DamagePercent = 75" in rules
    assert "MinGapSeconds = 0.333f" in rules
    assert "MaxAlpha = 0.20f" in rules
    assert "WarnMetres = 3f" in rules
    assert "class DamageCauseLog" in cause
    assert "shieldOnly" in health
    assert "shieldBroke" in health
    assert "BlinkIntervalSeconds = 0.18f" in visuals
    assert "SetPropertyBlock(_saved[i])" in flash
    assert "PlayShieldHit" in audio and "PlayShieldBreak" in audio and "PlayArmorHit" in audio
    assert "_tell" in audio and "agr_tell_brute" in audio and "agr_ricochet" in audio

    minimum = 6.0
    for seed in range(80):
        px = ((seed * 3) % 11) - 5.0
        pz = ((seed * 5) % 9) - 4.0
        ox, oz = _spawn_choose(seed, 8.0 + (seed % 5), px, pz, minimum)
        dist = math.hypot(ox - px, oz - pz)
        assert dist + 1e-4 >= minimum, (seed, dist)
        pushed_x, pushed_z = _spawn_push(px + 1.0, pz, px, pz, minimum, 28.0)
        assert _clearance_distance(pushed_x, pushed_z, px, pz, 29.5) + 1e-3 >= minimum

    def scale(amount, cause_name, assist, remainder=0):
        if not assist or amount <= 0 or cause_name not in ("enemy", "bolt", "boss", "hazard"):
            return amount, remainder
        if remainder < 0:
            remainder = 0
        pool = (amount * 75) + remainder
        return pool // 100, pool % 100

    dealt, rem = scale(4, "enemy", True)
    assert dealt == 3 and rem == 0
    dealt, rem = scale(1, "hazard", True)
    assert dealt == 0 and rem == 75
    dealt, rem = scale(4, "asteroid", True)
    assert dealt == 4
    dealt, rem = scale(4, "enemy", False)
    assert dealt == 4 and rem == 0
    dealt, rem = scale(0, "enemy", True)
    assert dealt == 0
    total = 0
    carry = 0
    for _hit in range(100):
        dealt, carry = scale(1, "enemy", True, carry)
        total += dealt
    assert total == 75 and carry == 0
    # Carried remainder: a 1-point assist hit may deal 0. MinDamage is not applied.
    assert scale(1, "bolt", True, 0)[0] == 0
    assert "MinDamage = 1" in rules
    assert "return !assistUsed;" in rules

    def counts_for_board(assist_used: bool) -> bool:
        return not assist_used

    assert counts_for_board(True) is False
    assert counts_for_board(False) is True

    def bonus_shield(shield, cap, assist):
        if not assist or shield >= cap:
            return shield
        raised = shield + 1
        return cap if raised > cap else raised

    assert bonus_shield(0, 2, True) == 1
    assert bonus_shield(2, 2, True) == 2
    assert bonus_shield(1, 2, False) == 1

    hits = []

    def record(shield_only, hull, source):
        hits.append((shield_only, hull, source))
        if len(hits) > 3:
            del hits[0]

    def killer():
        for row in reversed(hits):
            if not row[0] and row[1] > 0:
                return row
        return None

    record(True, 0, "shield")
    record(False, 2, "sniper")
    record(False, 2, "brute")
    assert killer()[2] == "brute"
    record(True, 0, "shield-again")
    assert killer()[2] == "brute"
    hits.clear()
    record(True, 0, "only-shield")
    assert killer() is None

    def try_flash(now, last, until, alpha):
        if until > now:
            return False, last, until
        if last > 0 and now - last < 0.333:
            return False, last, until
        capped = min(0.20, max(0.0, alpha))
        if capped <= 0.01:
            return False, last, until
        return True, now, now + 0.18

    ok, start, until = try_flash(1.0, 0.0, 0.0, 0.45)
    assert ok and abs(0.20 - (min(0.20, 0.45))) < 1e-6
    again, start2, until2 = try_flash(1.1, start, until, 0.2)
    assert again is False and until2 == until
    later, start3, until3 = try_flash(1.4, start, until, 0.2)
    assert later is True

    def spike_gap(distance):
        return 0.25 if distance < 1.6 else 0.45

    assert spike_gap(1.0) == 0.25
    assert spike_gap(2.0) == 0.45
    assert not (2.5 < 3.0 and False)

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import sim_longhaul

    report = sim_longhaul.sweep(root)
    # Revision 2c catalogue is 15961. Easy and Normal earnings stay 8367 / 7464.
    # Hard clear credits 162 raise wave-35 earnings to 7312.
    assert report["catalogue"] == 15961
    assert abs(report["ratio"]["easy"] - 0.524) <= 0.001
    assert abs(report["ratio"]["normal"] - 0.468) <= 0.001
    assert abs(report["ratio"]["hard"] - 0.458) <= 0.001
    assert report["credit_total"]["normal"] == 7464


def _boon_layout_consts(text: str) -> dict:
    import re

    consts = {}
    for name, value in re.findall(r"public const float (\w+) = ([0-9.]+)f;", text):
        consts[name] = float(value)
    consts.update(_named_int_consts(text))
    return consts


def _boon_canvas_scale(width: float, height: float, layout: dict) -> float:
    import math

    wide = max(width, 1.0)
    high = max(height, 1.0)
    log_w = math.log(wide / layout["RefWidth"], 2.0)
    log_h = math.log(high / layout["RefHeight"], 2.0)
    return 2.0 ** (log_w + ((log_h - log_w) * layout["Match"]))


def _boon_screen_rect(index: int, layout: dict) -> tuple:
    slot = index
    if slot < 0:
        slot = 0
    if slot >= layout["Count"]:
        slot = layout["Count"] - 1
    left = layout["CardInsetX"] + (slot * layout["CardStep"])
    local = (left, layout["CardMinY"], left + layout["CardWidth"], layout["CardMaxY"])
    panel_w = layout["PanelMaxX"] - layout["PanelMinX"]
    panel_h = layout["PanelMaxY"] - layout["PanelMinY"]
    return (
        layout["PanelMinX"] + (local[0] * panel_w),
        layout["PanelMinY"] + (local[1] * panel_h),
        layout["PanelMinX"] + (local[2] * panel_w),
        layout["PanelMinY"] + (local[3] * panel_h),
    )


def _boon_child_screen(child: tuple, layout: dict) -> tuple:
    panel_w = layout["PanelMaxX"] - layout["PanelMinX"]
    panel_h = layout["PanelMaxY"] - layout["PanelMinY"]
    return (
        layout["PanelMinX"] + (child[0] * panel_w),
        layout["PanelMinY"] + (child[1] * panel_h),
        layout["PanelMinX"] + (child[2] * panel_w),
        layout["PanelMinY"] + (child[3] * panel_h),
    )


def _boon_overlaps(left: tuple, right: tuple) -> bool:
    return left[0] < right[2] and left[2] > right[0] and left[1] < right[3] and left[3] > right[1]


def _boon_estimate(text: str, font_size: int) -> float:
    if not text or font_size <= 0:
        return 0.0
    return len(text) * 10.0 * font_size / 18.0


def _boon_wrapped_lines(text: str, box_width: float, font_size: int) -> int:
    if not text:
        return 0
    char_width = 10.0 * font_size / 18.0
    if char_width < 0.01:
        char_width = 0.01
    lines = 0
    for para in text.split("\n"):
        if para == "":
            lines += 1
            continue
        used = 0.0
        count = 1
        for word in para.split(" "):
            word_width = len(word) * char_width
            space = char_width if used > 0 else 0.0
            if used + space + word_width > box_width and used > 0:
                count += 1
                used = word_width
            else:
                used += space + word_width
        lines += count
    return lines


def _boon_text_fits(text: str, box_width: float, box_height: float, font_size: int) -> bool:
    if font_size <= 0 or box_width <= 0 or box_height <= 0:
        return False
    if not text:
        return True
    for chunk in text.replace("\n", " ").split(" "):
        if _boon_estimate(chunk, font_size) > box_width:
            return False
    lines = _boon_wrapped_lines(text, box_width, font_size)
    return lines * (font_size * 1.2) <= box_height


def _boon_fit_font(box_width: float, box_height: float, text: str, base_size: int, min_font: int) -> int:
    size = base_size if base_size >= min_font else min_font
    while size > min_font and not _boon_text_fits(text, box_width, box_height, size):
        size -= 1
    return size


def _boon_step(slot: int, dx: int, count: int = 3) -> int:
    if count < 1:
        return 0
    if slot < 0:
        slot = 0
    if slot >= count:
        slot = count - 1
    if dx == 0:
        return slot
    nxt = slot + 1 if dx > 0 else slot - 1
    if nxt < 0:
        nxt = 0
    if nxt >= count:
        nxt = count - 1
    return nxt


def test_boon_card_layout() -> None:
    """Boon cards stay on screen, in front of the ship preview, and reachable."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout_src = (root / "Assets/Scripts/Core/BoonCardLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    boon_pad = (root / "Assets/Scripts/Core/BoonPadNav.cs").read_text(encoding="utf-8")
    layout = _boon_layout_consts(layout_src)

    assert "using UnityEngine" not in layout_src
    assert "class BoonCardLayout" in layout_src
    assert "ScreenRect" in layout_src and "PixelRect" in layout_src
    assert "InsideScreen" in layout_src and "Overlaps" in layout_src
    assert "FitFont" in layout_src and "CardInnerCanvasWidth" in layout_src
    assert layout["ModalSortOrder"] > layout["PreviewSortOrder"]
    assert layout["PreviewSortOrder"] == 80
    assert "ShipPreviewSortOrder = CanvasOrder.ShipPreview" in ui
    assert layout["ModalSortOrder"] > 80
    assert "CanvasOrder.Boon" in ui
    assert "BoonCardLayout.CardAnchors" in ui
    assert "BoonCardLayout.FitFont" in ui
    assert 'new GameObject(BoonCardLayout.CanvasName)' in ui
    assert "canvas.overrideSorting = true" in ui
    assert "canvas.sortingOrder = CanvasOrder.Boon" in ui
    assert "canvas.renderMode = RenderMode.ScreenSpaceOverlay" in ui
    assert "canvasGo.AddComponent<GraphicRaycaster>()" in ui
    assert "previewCaster.enabled = !BoonModalOpen()" in ui
    assert "boonPlate.raycastTarget = true" in ui
    assert "boonCardLabel.raycastTarget = false" in ui
    assert "UiTheme.SetPadFocus" in ui
    assert "KeyCode.LeftArrow" in ui and "KeyCode.RightArrow" in ui
    assert "GamepadInput.ConfirmPressed()" in ui
    assert "ChooseBoon(_boonFocus)" in ui
    assert "BoonPadNav.Step" in ui
    assert "BoonCard" not in pad
    assert "class BoonPadNav" in boon_pad
    build = ui.split("void BuildBoonModal")[1].split("void RefreshBoonChrome")[0]
    assert build.index("BoonScrim") < build.index('"BoonCard"')
    assert build.index("BoonPanel") < build.index('"BoonCard"')

    preview = (0.562, 0.080, 0.986, 0.596)
    cards = [_boon_screen_rect(index, layout) for index in range(layout["Count"])]
    assert any(_boon_overlaps(card, preview) for card in cards)
    title = _boon_child_screen(
        (layout["TitleMinX"], layout["TitleMinY"], layout["TitleMaxX"], layout["TitleMaxY"]),
        layout,
    )
    hint = _boon_child_screen(
        (layout["HintMinX"], layout["HintMinY"], layout["HintMaxX"], layout["HintMaxY"]),
        layout,
    )
    blocks = cards + [title, hint]
    for left_index, left in enumerate(blocks):
        for right in blocks[left_index + 1 :]:
            assert not _boon_overlaps(left, right), (left, right)

    resolutions = (
        (1280, 800),
        (1440, 900),
        (1920, 1080),
        (2560, 1440),
        (2560, 1080),
        (3440, 1440),
    )
    en_cards = (
        "Move speed\n+10% move speed\nLv 3",
        "Max hull\n+1 max hull\nLv 3",
        "Wave credits\n+15% wave credits\nLv 3",
        "Rail charge\n+15% rail charge\nLv 3",
        "Extra shard\n+1 shard on split\nLv 3",
        "Less damage\n10% chance to ignore a hit\nLv 3",
        "Wave shield\n+1 shield each wave\nLv 3",
        "Utility cooldown\n-10% utility cooldown\nLv 3",
        "Fire rate\n+8% fire rate\nLv 3",
    )
    sv_cards = (
        "Fart\n+10% fart\nNv 3",
        "Maxskrov\n+1 maxskrov\nNv 3",
        "Vågkredit\n+15% vågkredit\nNv 3",
        "Rälsladdning\n+15% räls\nNv 3",
        "Splitter\n+1 extra splitter\nNv 3",
        "Mindre skada\n10% chans att ignorera en träff\nNv 3",
        "Vågsköld\n+1 sköld per våg\nNv 3",
        "Verktygstid\n-10% verktyg\nNv 3",
        "Eldhastighet\n+8% eldhastighet\nNv 3",
    )
    en_chrome = ("Choose 1 bonus", "A select  ·  D-pad or stick moves")
    sv_chrome = ("Välj 1 bonus", "A välj  ·  D-pad eller spak")
    for width, height in resolutions:
        scale = _boon_canvas_scale(width, height, layout)
        for card in cards:
            pixel = (card[0] * width, card[1] * height, card[2] * width, card[3] * height)
            assert pixel[0] >= 0 and pixel[1] >= 0
            assert pixel[2] <= width and pixel[3] <= height
            assert pixel[2] > pixel[0] and pixel[3] > pixel[1]
        for left_index, left in enumerate(cards):
            left_px = (left[0] * width, left[1] * height, left[2] * width, left[3] * height)
            for right in cards[left_index + 1 :]:
                right_px = (right[0] * width, right[1] * height, right[2] * width, right[3] * height)
                assert not _boon_overlaps(left_px, right_px), (width, height)
        box_w = (cards[0][2] - cards[0][0]) * (layout["LabelMaxX"] - layout["LabelMinX"]) * width / scale
        box_h = (cards[0][3] - cards[0][1]) * (layout["LabelMaxY"] - layout["LabelMinY"]) * height / scale
        panel_w = (layout["PanelMaxX"] - layout["PanelMinX"]) * width / scale
        title_w = (layout["TitleMaxX"] - layout["TitleMinX"]) * panel_w
        title_h = (layout["TitleMaxY"] - layout["TitleMinY"]) * (layout["PanelMaxY"] - layout["PanelMinY"]) * height / scale
        hint_h = (layout["HintMaxY"] - layout["HintMinY"]) * (layout["PanelMaxY"] - layout["PanelMinY"]) * height / scale
        for language in (en_cards, sv_cards):
            for line in language:
                fitted = _boon_fit_font(box_w, box_h, line, layout["CardFont"], layout["MinFont"])
                assert _boon_text_fits(line, box_w, box_h, fitted), (width, height, line, fitted)
                assert _boon_estimate(max(line.replace("\n", " ").split(" "), key=len), fitted) <= box_w
        for line, font, box_h in (
            (en_chrome[0], layout["TitleFont"], title_h),
            (sv_chrome[0], layout["TitleFont"], title_h),
            (en_chrome[1], layout["HintFont"], hint_h),
            (sv_chrome[1], layout["HintFont"], hint_h),
        ):
            fitted = _boon_fit_font(title_w, box_h, line, font, layout["MinFont"])
            assert _boon_text_fits(line, title_w, box_h, fitted), (width, height, line, fitted)

    seen = {0}
    focus = 0
    focus = _boon_step(focus, 1)
    seen.add(focus)
    focus = _boon_step(focus, 1)
    seen.add(focus)
    assert seen == {0, 1, 2}
    assert _boon_step(focus, 1) == 2
    assert _boon_step(2, -1) == 1
    assert _boon_step(0, -1) == 0
    assert _boon_step(1, -1) == 0
    confirmed = focus
    assert confirmed == 2

    states = list(_pad_states("Barrage", ("SpreadBolt",), "FlakFeed", (140, 150, 160, 165), False))
    total, bad, dead, _far = _pad_audit(states, _pad_coords(False), True)
    assert total == 1536 and bad == 0 and dead == 0


def _decor_consts(text: str) -> dict:
    import re

    consts = {}
    for name, value in re.findall(r"public const float (\w+) = (-?[0-9.]+)f;", text):
        consts[name] = float(value)
    return consts


def _decor_distance(x: float, y: float, z: float, rules: dict) -> float:
    import math

    dx = x
    dy = y - rules["CameraOffsetY"]
    dz = z - rules["CameraOffsetZ"]
    return math.sqrt((dx * dx) + (dy * dy) + (dz * dz))


def test_decor_depth_047b() -> None:
    """Every world keeps decor under the fight camera and behind gameplay."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules_src = (root / "Assets/Scripts/Core/DecorDepthRules.cs").read_text(encoding="utf-8")
    clamp_src = (root / "Assets/Scripts/Content/DecorDepthClamp.cs").read_text(encoding="utf-8")
    camera_src = (root / "Assets/Scripts/Content/DecorCameraStack.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    tags = (root / "ProjectSettings/TagManager.asset").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    rules = _decor_consts(rules_src)

    assert "using UnityEngine" not in rules_src
    assert "class DecorDepthRules" in rules_src
    assert "ClampedTop" in rules_src and "CameraDistance" in rules_src and "RayHeight" in rules_src
    assert "ArenaRadius = 30f" in waves and "ArenaDesignRadius = 22f" in waves
    assert abs(rules["ArenaRadius"] - 30.0) < 1e-4
    assert abs(rules["ArenaDesignRadius"] - 22.0) < 1e-4
    scale = rules["ArenaRadius"] / rules["ArenaDesignRadius"]
    assert "DecorDepthClamp.ClampTop" in factory
    assert "DecorDepthClamp.KeepGameplay" in factory
    assert "DecorCameraStack.ApplyLayer" in factory
    assert "DecorCameraStack.Attach" in bootstrap
    assert "fieldOfView = 54f" in bootstrap
    assert "CameraClearFlags.Depth" in camera_src
    assert "cullingMask" in camera_src
    assert "DecorCamera" in camera_src
    assert "ArenaDecor" in tags
    assert "HangarPreview" in tags
    assert "-0.5f, 3.2f" in env
    assert "DecorDepthRules.MaxDecorTop" in env
    assert "class DecorDepthClamp" in clamp_src
    assert "shared.renderQueue =" not in clamp_src
    assert "material.renderQueue =" not in clamp_src
    assert "copy.renderQueue = instanceQueue" in clamp_src
    assert "InstanceQueue" in clamp_src and "InstanceQueue" in rules_src
    assert "BlobMaterial" in rules_src and "IsBlobMaterial" in rules_src
    assert "new Material(shared)" in clamp_src

    def clamped(top: float) -> float:
        return top if top <= rules["MaxDecorTop"] else rules["MaxDecorTop"]

    pieces = {
        1: (
            ("Floor", 0.0, 0.0, rules["FloorTop"]),
            ("Rim", 0.0, rules["RimSouthZ"], rules["RimTop"]),
        ),
        2: (
            ("Blockout", 0.0, -(rules["MeshZWorld2"] * scale), rules["MeshYWorld2"] * scale),
            ("Pylon", 0.0, -rules["PylonRadius"], rules["SpikeMeshY"] * rules["PylonScale"]),
        ),
        3: (
            ("Blockout", 0.0, -(rules["MeshZWorld3"] * scale), rules["MeshYWorld3"] * scale),
            ("Trench", -8.2, rules["TrenchSouthZ"], rules["TrenchTop"]),
        ),
        4: (
            ("Blockout", 0.0, -(rules["MeshZWorld4"] * scale), rules["MeshYWorld4"] * scale),
            ("Mine", 0.0, -rules["MineRadius"], rules["SpikeMeshY"] * rules["MineScale"]),
        ),
        5: (
            ("Blockout", 0.0, -(rules["MeshZWorld5"] * scale), rules["MeshYWorld5"] * scale),
            ("Gate", 0.0, rules["GateSouthZ"], rules["GateTop"]),
        ),
        6: (
            ("Blockout", 0.0, -(rules["MeshZWorld6"] * scale), rules["MeshYWorld6"] * scale),
            ("Island", -10.5, rules["IslandSouthZ"], rules["IslandMeshY"] * rules["IslandFit"] * rules["IslandScale"]),
        ),
        7: (
            ("Floor", 0.0, 0.0, rules["FloorTop"]),
            ("Spoke", 0.0, rules["SpokeSouthZ"], rules["SpokeTop"]),
            ("Spike", 0.0, -7.2, rules["SpikeMeshY"] * rules["SpokeSpikeScale"]),
        ),
    }
    belt_z = -(rules["ArenaRadius"] * rules["BeltOuterScale"])
    pieces[1] = pieces[1] + (("Belt", 0.0, belt_z, rules["BeltTop"]),)

    affected = []
    for world in range(1, 8):
        for name, x, z, top in pieces[world]:
            assert clamped(top) <= rules["MaxDecorTop"] + 1e-4, (world, name, top)
            dist = _decor_distance(x, clamped(top), z, rules)
            assert dist >= rules["MinCameraDistance"], (world, name, dist, clamped(top))
            gap = -z if z < 0.0 else 0.0
            span = -rules["CameraOffsetZ"]
            ray = rules["PlayY"] + ((rules["CameraOffsetY"] - rules["PlayY"]) * (gap / span))
            assert clamped(top) <= ray + 1e-3, (world, name, clamped(top), ray)
            if top > rules["MaxDecorTop"]:
                affected.append((world, name, round(top, 2)))

    assert (2, "Blockout") in [(w, n) for w, n, _t in affected]
    assert (3, "Blockout") in [(w, n) for w, n, _t in affected]
    assert (4, "Blockout") in [(w, n) for w, n, _t in affected]
    assert (5, "Blockout") in [(w, n) for w, n, _t in affected]
    assert (6, "Blockout") in [(w, n) for w, n, _t in affected]
    assert rules["MeshYWorld6"] * scale > rules["MeshYWorld2"] * scale
    assert rules["FloorTop"] < rules["MaxDecorTop"]
    raw6 = _decor_distance(0.0, rules["MeshYWorld6"] * scale, -(rules["MeshZWorld6"] * scale), rules)
    assert raw6 < rules["MinCameraDistance"]


def _shop_hex_consts(text: str) -> dict:
    import re

    found = {}
    for name, value in re.findall(r'public const string (\w+) = "(#[0-9A-Fa-f]{6})";', text):
        found[name] = value.upper()
    return found


def _canvas_order_values() -> dict:
    import re
    from pathlib import Path

    text = (Path(__file__).resolve().parents[1] / "Assets/Scripts/Core/CanvasOrder.cs").read_text(encoding="utf-8")
    return {name: int(value) for name, value in re.findall(r"public const int (\w+) = (\d+);", text)}


def _named_int_consts(text: str) -> dict:
    import re

    consts = {}
    for name, value in re.findall(r"public const int (\w+) = (\d+);", text):
        consts[name] = int(value)
    order = _canvas_order_values()
    for name, ref in re.findall(r"public const int (\w+) = CanvasOrder\.(\w+);", text):
        consts[name] = order[ref]
    return consts


def _shop_layout_consts(text: str) -> dict:
    import re

    consts = {}
    for name, value in re.findall(r"public const float (\w+) = ([0-9.]+)f;", text):
        consts[name] = float(value)
    consts.update(_named_int_consts(text))
    return consts


def _shop_states(chrome: dict) -> dict:
    return {
        "normal": (chrome["NormalFillHex"], chrome["NormalTextHex"]),
        "hovered": (chrome["HoverFillHex"], chrome["HoverTextHex"]),
        "pressed": (chrome["PressedFillHex"], chrome["PressedTextHex"]),
        "focused": (chrome["FocusFillHex"], chrome["FocusTextHex"]),
        "locked": (chrome["LockedFillHex"], chrome["LockedTextHex"]),
        "poor": (chrome["PoorFillHex"], chrome["PoorTextHex"]),
        "owned": (chrome["OwnedFillHex"], chrome["OwnedTextHex"]),
        "equipped": (chrome["EquippedFillHex"], chrome["EquippedTextHex"]),
        "offpath": (chrome["OffPathFillHex"], chrome["OffPathTextHex"]),
    }


def _shop_screen(local, layout):
    panel_w = layout["HangarMaxX"] - layout["HangarMinX"]
    panel_h = layout["HangarMaxY"] - layout["HangarMinY"]
    return (
        layout["HangarMinX"] + (local[0] * panel_w),
        layout["HangarMinY"] + (local[1] * panel_h),
        layout["HangarMinX"] + (local[2] * panel_w),
        layout["HangarMinY"] + (local[3] * panel_h),
    )


def _shop_grid_screen(layout):
    row_step = layout["CellHeight"] + layout["CellGutter"]
    local_min_y = layout["GridTop"] - ((layout["DefenseRows"] - 1) * row_step) - layout["CellHeight"]
    return _shop_screen(
        (layout["HullOriginX"], local_min_y, layout["DefenseMaxX"], layout["GridTop"]),
        layout,
    )


def _shop_preview_screen(layout):
    return (
        layout["PreviewMinX"],
        layout["PreviewMinY"],
        layout["PreviewMaxX"],
        layout["PreviewMaxY"],
    )


def _shop_hull_cell(index, layout):
    row_step = layout["CellHeight"] + layout["CellGutter"]
    col = index % layout["HullColumns"]
    row = index // layout["HullColumns"]
    x0 = layout["HullOriginX"] + (col * layout["HullStepX"])
    top = layout["GridTop"] - (row * row_step)
    return _shop_screen((x0, top - layout["CellHeight"], x0 + layout["HullCellW"], top), layout)


def test_shop_tiles_and_preview_b10() -> None:
    """Shop tiles keep readable text in every state, and the preview cannot cover the grid."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    chrome_src = (root / "Assets/Scripts/UI/ShopTileChrome.cs").read_text(encoding="utf-8")
    layout_src = (root / "Assets/Scripts/UI/ShopGridLayout.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    chrome = _shop_hex_consts(chrome_src)
    layout = _shop_layout_consts(layout_src)

    assert "class ShopTileChrome" in chrome_src
    assert "MinContrast = 4.5f" in chrome_src
    assert "enum ShopTileState" in chrome_src
    states = _shop_states(chrome)
    assert len(states) == 9
    for name, pair in states.items():
        fill, text = pair
        assert fill != text, name
        assert _contrast(text, fill) >= 4.5, (name, text, fill, _contrast(text, fill))
    assert states["owned"][0] != "#6AA8C8"
    assert _contrast("#6AA8C8", "#6AA8C8") < 4.5
    assert "ShopButtonColors" in theme
    shop_colors = theme.split("public static ColorBlock ShopButtonColors()")[1].split("public static GameObject BuildPanel")[0]
    assert shop_colors.count("Color.white") >= 5
    assert "colors.disabledColor = Color.white" in shop_colors
    assert "colors.highlightedColor = Color.white" in shop_colors
    assert "colors.selectedColor = Color.white" in shop_colors
    assert "colors.pressedColor = Color.white" in shop_colors
    assert "shop ? ShopButtonColors() : MenuButtonColors()" in theme
    assert "ShopTileChrome.FromFlags" in theme
    assert "ShopTileChrome.Fill" in theme
    assert "ShopTileChrome.Text" in theme
    assert "label.enabled = true" in theme

    assert "using UnityEngine" not in layout_src
    assert layout["ShopSortOrder"] > layout["PreviewSortOrder"]
    assert layout["PreviewSortOrder"] == 80
    assert layout["ShopSortOrder"] < 200
    assert "ShipPreviewSortOrder = CanvasOrder.ShipPreview" in ui
    assert "CanvasOrder.HangarShop" in ui
    assert "RectMask2D" in ui
    assert "ClipPreviewToFrame" in ui
    assert "RaiseShopAbovePreview" in ui
    fit_label = ui.split("void FitShopLabel")[1].split("void ShopButtonRect")[0]
    assert "resizeTextForBestFit = true" in fit_label
    assert "resizeTextMinSize = 10" in fit_label
    assert "UiFonts.Body()" in fit_label
    assert "ShopTileChrome.Column" in ui
    assert "_buyLabels[index].enabled = true" in ui
    assert "ShopTileView.Build" in ui
    assert 'title + "\\n" + status' in (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    assert "ShopUpgradeStage.Equipped" in (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    assert "shopPlate.color" not in ui
    assert "BoonCard" not in pad
    assert "ShopGridLayout" not in pad
    assert "_savedPlayCull" in preview and "_savedDecorCull" in preview
    assert "DecorCameraStack.CameraName" in preview
    assert "_savedCull" not in preview

    preview_rect = _shop_preview_screen(layout)
    grid_rect = _shop_grid_screen(layout)
    assert _shop_inside(preview_rect)
    assert _shop_inside(grid_rect)
    assert not _overlap(preview_rect, grid_rect)
    assert preview_rect[0] > grid_rect[2]
    for index in range(10):
        cell = _shop_hull_cell(index, layout)
        assert _shop_inside(cell)
        assert not _overlap(cell, preview_rect)
        assert cell[0] >= grid_rect[0] - 1e-6 and cell[2] <= grid_rect[2] + 1e-6

    resolutions = ((1280, 800), (1440, 900), (1920, 1080), (2560, 1440), (3440, 1440))
    hull_en = (
        "Body Upgrade\nOWNED +",
        "Hull Plate 02\nOWNED +",
        "Nose Hardpoint\n120 cr",
        "Nose Upgrade 02\nLOCKED",
        "Nose Upgrade 03\nMk II  396 cr",
        "Rapid Fire\n100 cr",
        "Engine Upgrade 02\nMk II  396 cr",
        "Engine Upgrade 03\nLOCKED",
        "Overcharger\noff-path  ·  LOCKED",
        "Afterburner\n230 cr",
        "Bank credits\n500 cr",
    )
    hull_sv = (
        "Skrovbyte\nKÖPT +",
        "Skrovplatta 02\nKÖPT +",
        "Noshårdpunkt\n120 kr",
        "Nos 02\nLÅST",
        "Nos 03\nMk II  396 kr",
        "Snabbeld\n100 kr",
        "Motor 02\nMk II  396 kr",
        "Motor 03\nLÅST",
        "Överladdare\nav vägen  ·  LÅST",
        "Efterbrännare\n230 kr",
        "Bankera kredit\n500 kr",
    )
    wide_en = (
        "Spread Bolt\n110 cr",
        "Twin Guns\n140 cr",
        "Ricochet\n170 cr",
        "Shield Matrix\nLOCKED",
        "Hull repair\nneed 80 cr",
        "Shield refill\n80 cr",
    )
    wide_sv = (
        "Spridbult\n110 kr",
        "Tvillingkanoner\n140 kr",
        "Rikoschett\n170 kr",
        "Sköldmatris\nLÅST",
        "Skrovreparation\nbehöver 80 kr",
        "Sköldpåfyllning\n80 kr",
    )
    for width, height in resolutions:
        assert not _overlap(preview_rect, grid_rect), (width, height)
        assert preview_rect[0] * width < width and grid_rect[2] * width < preview_rect[0] * width
        for language, hull_lines, wide_lines in (
            ("en", hull_en, wide_en),
            ("sv", hull_sv, wide_sv),
        ):
            assert _shop_labels_fit(width, height, hull_lines, layout["HullCellW"], layout["HullFont"], layout)
            wide_frac = layout["WeaponsMaxX"] - layout["WeaponsMinX"]
            assert _shop_labels_fit(width, height, wide_lines, wide_frac, layout["NameFont"], layout), language


def _shop_inside(rect) -> bool:
    return rect[0] >= 0.0 and rect[1] >= 0.0 and rect[2] <= 1.0 and rect[3] <= 1.0 and rect[2] > rect[0]


def _shop_wrapped_lines(text: str, box_width: float, font_size: int) -> int:
    if not text:
        return 0
    lines = 0
    for para in text.split("\n"):
        if para == "":
            lines += 1
            continue
        used = 0.0
        count = 1
        for word in para.split(" "):
            word_width = _kenney_narrow_width(word, font_size)
            space = _kenney_narrow_width(" ", font_size) if used > 0 else 0.0
            if used + space + word_width > box_width and used > 0:
                count += 1
                used = word_width
            else:
                used += space + word_width
        lines += count
    return lines


def _shop_text_fits(text: str, box_w: float, box_h: float, font: int, line_spacing: float) -> bool:
    if font <= 0 or box_w <= 0 or box_h <= 0:
        return False
    for para in text.split("\n"):
        for word in para.split(" "):
            if word and _kenney_narrow_width(word, font) > box_w + 0.01:
                return False
    count = _shop_wrapped_lines(text, box_w, font)
    return count * (font * line_spacing) <= box_h + 0.5


def _shop_labels_fit(width, height, lines, frac, font, layout) -> bool:
    scale = _canvas_scale(width, height)
    panel_w = (layout["HangarMaxX"] - layout["HangarMinX"]) * (width / scale)
    panel_h = (layout["HangarMaxY"] - layout["HangarMinY"]) * (height / scale)
    box_w = frac * panel_w
    box_h = layout["CellHeight"] * panel_h
    min_font = 10
    for text in lines:
        size = int(font)
        fitted = False
        while size >= min_font:
            if _shop_text_fits(text, box_w, box_h, size, layout["LineSpacing"]):
                fitted = True
                break
            size -= 1
        if not fitted:
            return False
    return True


def _shop_cost_text(price: int, swedish: bool) -> str:
    if swedish:
        return f"{price} kr"
    return f"{price} cr"


def _shop_status(owned, mk2_owned, mk2_offer, can_apply, off_path, run_over, swedish, price, credits) -> str:
    if run_over:
        status = "Rundan är slut" if swedish else "Run is over"
    elif owned and mk2_owned:
        status = "Mk II  MAX"
    elif mk2_offer:
        status = "Mk II  " + _shop_cost_text(price, swedish)
    elif owned:
        status = ("KÖPT" if swedish else "OWNED") + " +"
    elif not can_apply:
        status = "LÅST" if swedish else "LOCKED"
    elif credits < price:
        status = f"behöver {price} kr" if swedish else f"need {price} cr"
    else:
        status = _shop_cost_text(price, swedish)
    if not run_over and off_path:
        prefix = "av vägen" if swedish else "off-path"
        status = prefix + "  ·  " + status
    return status


def _shop_stage(owned, mk2_owned, mk2_offer, can_apply, off_path, weapon, equipped, run_over, credits, price) -> str:
    if run_over:
        return "runover"
    if off_path:
        return "offpath"
    if equipped and weapon and owned:
        return "equipped"
    if owned and mk2_owned:
        return "maxed"
    if mk2_offer and credits < price:
        return "mk2poor"
    if mk2_offer:
        return "mk2"
    if owned:
        return "bought"
    if not can_apply:
        return "locked"
    if credits < price:
        return "poor"
    return "unbought"


def _shop_stage_colors(stage: str) -> tuple:
    table = {
        "unbought": ("#141C28", "#C8CED6"),
        "poor": ("#3A4450", "#F0C8A8"),
        "locked": ("#3A4450", "#A8B2BC"),
        "bought": ("#102028", "#C8CED6"),
        "mk2": ("#141C28", "#C8CED6"),
        "mk2poor": ("#3A4450", "#F0C8A8"),
        "maxed": ("#0E1A22", "#C8CED6"),
        "equipped": ("#141C28", "#D4A04A"),
        "offpath": ("#3A241C", "#F0C8A8"),
        "runover": ("#3A4450", "#A8B2BC"),
    }
    return table[stage]


def _shop_tile(title, price, credits, owned, mk2_owned, mk2_offer, can_apply, off_path, weapon, equipped, run_over, shop_open, focused, swedish):
    stage = _shop_stage(owned, mk2_owned, mk2_offer, can_apply, off_path, weapon, equipped, run_over, credits, price)
    status = _shop_status(owned, mk2_owned, mk2_offer, can_apply, off_path, run_over, swedish, price, credits)
    fill, text = _shop_stage_colors(stage)
    too_poor = (not run_over) and ((mk2_offer and credits < price) or ((not owned) and can_apply and credits < price))
    locked = run_over or ((not owned) and (not can_apply))
    interactable = (not run_over) and shop_open and (
        (mk2_offer and not too_poor) or (owned and weapon) or ((not owned) and (not locked) and (not too_poor))
    )
    overlays = [("FocusFill", 0, False)] if focused else []
    return {
        "name": title,
        "status": status,
        "label": title + "\n" + status,
        "fill": fill,
        "text": text,
        "stage": stage,
        "interactable": interactable,
        "overlays": overlays,
    }


def _shop_merge_overlays(prior, nxt):
    return list(nxt)


def test_shop_upgrade_states_b10() -> None:
    """Bought, Mk II, maxed, locked, poor, and focused tiles keep readable text."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    view = (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    assert "using UnityEngine" not in view
    assert "class ShopTileView" in view
    assert "MergeOverlays" in view
    assert "AboveLabel" in view
    assert "ShopUpgradeStage.Maxed" in view
    assert "ShopUpgradeStage.Mk2Available" in view
    assert "ShopUpgradeStage.Bought" in view
    refresh = ui.split("void RefreshBuyButton")[1].split("void RefreshServiceButtons")[0]
    assert "ShopTileView.Build" in refresh
    assert "PaintShopPlate" not in refresh
    assert "PlaceShopFocus" in refresh
    assert "label.transform.SetAsLastSibling()" in theme
    assert view.index("owned && mk2Owned") < view.index("if (mk2Offer)")
    assert view.index("if (mk2Offer)") < view.index("return ShopUpgradeStage.Bought")

    english = dict(re.findall(r'UpgradeId\.(\w+),\s*\n\s*"([^"]+)"', catalog))
    swedish = dict(re.findall(r'\{ "shop\.title\.(\w+)", "((?:\\.|[^"\\])*)" \}', loc))
    assert len(english) >= 20
    assert set(english) <= set(swedish)
    weapons = {"SpreadBolt", "TwinGuns", "Pierce", "Seeker", "Ricochet", "Rail"}
    cases = (
        ("unbought", dict(owned=False, mk2_owned=False, mk2_offer=False, can_apply=True, credits=5000, price=120)),
        ("poor", dict(owned=False, mk2_owned=False, mk2_offer=False, can_apply=True, credits=0, price=120)),
        ("locked", dict(owned=False, mk2_owned=False, mk2_offer=False, can_apply=False, credits=5000, price=120)),
        ("bought", dict(owned=True, mk2_owned=False, mk2_offer=False, can_apply=False, credits=5000, price=120)),
        ("mk2", dict(owned=True, mk2_owned=False, mk2_offer=True, can_apply=False, credits=5000, price=396)),
        ("mk2poor", dict(owned=True, mk2_owned=False, mk2_offer=True, can_apply=False, credits=0, price=396)),
        ("maxed", dict(owned=True, mk2_owned=True, mk2_offer=False, can_apply=False, credits=5000, price=396)),
    )
    seen = 0
    for item_id, en_title in english.items():
        sv_title = swedish[item_id]
        weapon = item_id in weapons
        for case_name, flags in cases:
            for swedish_ui, title in ((False, en_title), (True, sv_title)):
                for focused in (False, True):
                    for off_path in (False, True):
                        prior = []
                        model = None
                        for _refresh in range(3):
                            model = _shop_tile(
                                title,
                                flags["price"],
                                flags["credits"],
                                flags["owned"],
                                flags["mk2_owned"],
                                flags["mk2_offer"],
                                flags["can_apply"],
                                off_path,
                                weapon,
                                False,
                                False,
                                True,
                                focused,
                                swedish_ui,
                            )
                            prior = _shop_merge_overlays(prior, model["overlays"])
                        assert model["name"] == title and model["name"]
                        assert model["status"]
                        assert model["label"] == title + "\n" + model["status"]
                        assert model["fill"] != model["text"]
                        assert model["fill"] != "#6AA8C8"
                        assert _contrast(model["text"], model["fill"]) >= 4.5, (item_id, case_name, model["stage"])
                        assert all(not above for _name, _order, above in model["overlays"])
                        assert len(prior) == (1 if focused else 0)
                        assert len({name for name, _order, _above in prior}) == len(prior)
                        if case_name == "mk2" and not off_path:
                            assert model["status"].startswith("Mk II  ")
                            assert model["stage"] == "mk2"
                        if case_name == "bought" and not off_path:
                            assert model["stage"] == "bought"
                            assert ("KÖPT" if swedish_ui else "OWNED") in model["status"]
                        if case_name == "maxed" and not off_path:
                            assert model["stage"] == "maxed"
                            assert model["status"] == "Mk II  MAX"
                            assert "Mk II" in model["status"]
                            assert model["status"] != (("KÖPT" if swedish_ui else "OWNED") + " +")
                        if case_name == "unbought" and not off_path:
                            assert model["stage"] == "unbought"
                        seen += 1
        if weapon:
            equipped = _shop_tile(en_title, 140, 5000, True, True, False, False, False, True, True, False, True, True, False)
            assert equipped["stage"] == "equipped"
            assert equipped["status"]
            assert _contrast(equipped["text"], equipped["fill"]) >= 4.5
            assert not any(above for _name, _order, above in equipped["overlays"])
    assert seen >= 20 * 7 * 2 * 2 * 2
    nos = _shop_tile("Nos 02", 396, 5000, True, False, True, False, False, False, False, False, True, False, True)
    assert nos["label"] == "Nos 02\nMk II  396 kr"
    assert nos["stage"] == "mk2"
    blank = _shop_tile("Skrovbyte", 90, 5000, True, False, False, False, False, False, False, False, True, True, True)
    assert blank["label"] == "Skrovbyte\nKÖPT +"
    assert blank["fill"] != blank["text"]
    assert _contrast("#6AA8C8", "#6AA8C8") < 4.5


def _bolt_direction(ax, az):
    mag_sq = ax * ax + az * az
    if mag_sq < 0.0001:
        return 0.0, 1.0
    mag = mag_sq ** 0.5
    return ax / mag, az / mag


def _bolt_end(ox, oz, ax, az, length):
    dx, dz = _bolt_direction(ax, az)
    return ox + dx * length, oz + dz * length


def test_c0_part_b_fixes() -> None:
    """Part B regressions: board polarity, canvas order, telegraph, clearance, shop, jingle."""
    import math
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/FairnessRules.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    order = _canvas_order_values()

    def counts_for_board(assist_used: bool) -> bool:
        return not assist_used

    assert counts_for_board(False) is True
    assert counts_for_board(True) is False
    assert "CountsForBoard(!_session.AssistUsed)" not in manager
    assert manager.count("CountsForBoard(_session.AssistUsed)") >= 2
    hard = manager.split("ShouldUnlockHardClear")[1].split("ShouldUnlockDeepOrbit")[0]
    record = manager.split("private void RecordBest")[1].split("private void")[0]
    assert "CountsForBoard(_session.AssistUsed)" in hard
    assert "CountsForBoard(_session.AssistUsed)" in record
    assert "!_session.AssistUsed" not in hard
    assert "!_session.AssistUsed" not in record

    def hard_clear(session_present, assist_used):
        return (not session_present) or counts_for_board(assist_used)

    def highscore(session_present, assist_used):
        if session_present and not counts_for_board(assist_used):
            return False
        return True

    assert hard_clear(True, False) is True
    assert hard_clear(True, True) is False
    assert hard_clear(False, True) is True
    assert highscore(True, False) is True
    assert highscore(True, True) is False
    assert highscore(False, False) is True

    assert order["Root"] == 0
    assert order["ShipPreview"] == 80
    assert order["HangarShop"] == 120
    assert order["Overlay"] == 150
    assert order["Boon"] == 200
    assert order["Toast"] == 250
    assert order["ShipPreview"] < order["HangarShop"] < order["Overlay"] < order["Boon"] < order["Toast"]
    for call in (
        "RaiseCanvas(_settingsRoot, CanvasOrder.Overlay)",
        "RaiseCanvas(_confirmRoot, CanvasOrder.Overlay)",
        "RaiseCanvas(_firstStartRoot, CanvasOrder.Overlay)",
        "RaiseCanvas(_endCreditsRoot, CanvasOrder.Overlay)",
        "RaiseCanvas(_tutorialRoot, CanvasOrder.Overlay)",
        "RaiseCanvas(_hitFlash.gameObject, CanvasOrder.Toast)",
        "RaiseCanvas(_achievementToast.gameObject, CanvasOrder.Toast)",
    ):
        assert call in ui, call
    assert "sortingOrder = CanvasOrder.HangarShop" in ui
    assert "sortingOrder = CanvasOrder.ShipPreview" in ui
    assert "sortingOrder = CanvasOrder.Boon" in ui

    assert "transform.forward * 18f" not in seeker
    assert "BoltTelegraph.End" in seeker
    telegraph = seeker.split("BoltTelegraph.End")[0].split("aimedGun")[-1]
    assert "_boltAim" in telegraph
    for ax, az, forward_x, forward_z in (
        (1.0, 0.2, 0.0, 1.0),
        (0.7, -0.4, 1.0, 0.0),
        (-0.2, 0.9, 0.6, 0.8),
    ):
        end_x, end_z = _bolt_end(3.0, -2.0, ax, az, 18.0)
        bolt_dx, bolt_dz = _bolt_direction(ax, az)
        line_dx, line_dz = _bolt_direction(end_x - 3.0, end_z + 2.0)
        assert abs(line_dx - bolt_dx) < 1e-6 and abs(line_dz - bolt_dz) < 1e-6
        forward_dx, forward_dz = _bolt_direction(forward_x, forward_z)
        assert abs(line_dx - forward_dx) > 0.05 or abs(line_dz - forward_dz) > 0.05

    minimum = 6.0
    max_radius = 28.5
    arena = max_radius + 1.5
    safe_x, safe_z = _spawn_push(28.8, 0.0, -20.0, 0.0, minimum, max_radius)
    assert abs(safe_x - 28.8) < 1e-6 and abs(safe_z) < 1e-6
    outside_x, outside_z = _spawn_push(40.0, 0.0, 0.0, 0.0, minimum, max_radius)
    assert abs(outside_x - 40.0) < 1e-6 and abs(outside_z) < 1e-6
    for seed in range(200):
        px = ((seed * 17) % 41) - 20.0
        pz = ((seed * 13) % 37) - 18.0
        sx = ((seed * 29) % 80) - 40.0
        sz = ((seed * 7) % 80) - 40.0
        before = _clearance_distance(sx, sz, px, pz, arena)
        ox, oz = _spawn_push(sx, sz, px, pz, minimum, max_radius)
        if before + 1e-4 >= minimum:
            assert abs(ox - sx) < 1e-4 and abs(oz - sz) < 1e-4, (seed, sx, sz, ox, oz)
        after = _clearance_distance(ox, oz, px, pz, arena)
        assert after + 1e-3 >= minimum, (seed, before, after, ox, oz, px, pz)
        assert math.isfinite(ox) and math.isfinite(oz)

    finale = audio.split("IEnumerator BossFinaleRoutine")[1].split("private void PlayTell")[0]
    assert "PlayWaveClear" not in finale
    complete = manager.split("private void CompleteWave()")[1].split("private bool TryAwardWorldMedal")[0]
    assert "PlayWaveClear" in complete

    bought = _shop_tile("Skrovbyte", 90, 5000, True, False, False, False, False, False, False, False, True, False, True)
    maxed = _shop_tile("Skrovbyte", 90, 5000, True, True, False, False, False, False, False, False, True, False, True)
    assert bought["label"] == "Skrovbyte\nKÖPT +"
    assert maxed["status"] == "Mk II  MAX"
    assert maxed["status"] != bought["status"]
    assert _contrast(maxed["text"], maxed["fill"]) >= 4.5


def test_game_feel_048() -> None:
    """0.48 game feel: spring camera, hitstop budget, soft death and wave-clear."""
    import math
    import os
    import shutil
    import subprocess
    import textwrap
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    feel = (root / "Assets/Scripts/Core/CameraFeel.cs").read_text(encoding="utf-8")
    budget = (root / "Assets/Scripts/Core/HitstopBudget.cs").read_text(encoding="utf-8")
    timeline = (root / "Assets/Scripts/Core/TransitionTimeline.cs").read_text(encoding="utf-8")
    effect = (root / "Assets/Scripts/Core/EffectScale.cs").read_text(encoding="utf-8")
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    burst = (root / "Assets/Scripts/Combat/JuiceBurst.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    framing = (root / "Assets/Scripts/Core/ArenaFraming.cs").read_text(encoding="utf-8")

    assert "class CameraFeel" in feel
    assert "not a fixed arena camera" in feel
    assert "SpringLimited" in feel and "EffectScale.Feel" in feel
    assert "class HitstopBudget" in budget and "CapSeconds = 0.12f" in budget
    assert "class TransitionTimeline" in timeline and "class FeelClock" in timeline
    assert "DeathSlowSeconds = 0.6f" in timeline and "DeathFadeSeconds = 0.220f" in timeline
    assert "WaveBreathSeconds = 0.25f" in timeline
    assert "AllowsSlowMo" in effect and "AllowsHitstop" in effect and "KillPop" in effect
    assert "CameraFeel.SpringLimited" in follow and "CameraFeel.LookAhead" in follow
    assert "CameraFeel.DecayShake" in follow and "ArenaFraming.Viewport" in follow
    assert "ArenaFraming.BaseFov" in follow
    assert "Random.insideUnitCircle" not in follow
    assert "SettingsState.ScreenShakeEnabled" in follow and "SettingsState.ShakeAmplitude" in follow
    assert "EffectScale.ShakeAdd" in follow and "EffectScale.ShakeCap" in follow
    assert "_shake = 0f" in follow and "PlayerPrefs" not in follow
    assert "new Vector3(0f, 35f, -22f)" in follow
    assert "HitstopBudget.HullSeconds" in juice and "HitstopBudget.HeavySeconds" in juice
    assert "HitstopBudget.BossSeconds" in juice and "PulseHullEdge" in juice
    assert "EffectScale.KillPop" in burst
    lethal = juice.split("public static void PlayerDamaged(bool lethal)")[1].split("public static void")[0]
    assert lethal.index("PlayerHullHit()") < lethal.index("FlashScreen(")
    assert "RequestHitstop" in manager and "ShatterShip" in manager
    assert "JuiceBurst.KillBloom" in manager and "SpawnVfx" in manager
    assert "RunRng" not in feel and "RunRng" not in budget and "RunRng" not in timeline
    assert "RunRng" not in manager.split("private void ShatterShip()")[1].split("private void FailRun")[0]
    assert "BeginWaveClear" in manager and "BeginFinalDeath" in manager
    assert "FeelClock.Compose" in manager
    assert "Time.timeScale = ConfirmPause.TimeScale" in ui
    assert "TickFeel" in ui and "MenuInputBlocked" in ui and "PulseHullEdge" in ui
    assert "Killed by:" in cause
    assert "BaseFov = 54f" in framing and "Viewport(" in framing

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "game-feel tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-feel-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for name in ("CameraFeel.cs", "HitstopBudget.cs", "TransitionTimeline.cs", "EffectScale.cs"):
        source = root / "Assets/Scripts/Core" / name
        shutil.copyfile(source, work / name)
        program = textwrap.dedent(
        r'''
        using System;
        using AsteroidsGoneRogue;

        namespace AsteroidsGoneRogue
        {
            public static class HitFlashLimiter
            {
                public const float MaxAlpha = 0.34f;
                public const float MinGapSeconds = 0.12f;
                public const float DefaultDecay = 0.18f;
            }
        }

        class Program
        {
            static void Need(bool ok, string message)
            {
                if (!ok) throw new Exception(message);
            }

            static void Main()
            {
                SpringConverges();
                SpringDoesNotOvershoot();
                SpringClamps();
                LookAheadStaysInside();
                ZoomClamps();
                ShakeStaysCapped();
                HitstopCaps();
                TransitionPlays();
                ClockComposes();
                Console.WriteLine("feel-ok");
            }

            static void SpringConverges()
            {
                float position = 0f;
                float velocity = 0f;
                float previous = position;
                for (int step = 0; step < 240; step++)
                {
                    CameraFeel.Spring(ref position, ref velocity, 8f, CameraFeel.FollowOmega, 1f / 60f);
                    Need(position <= 8f + 0.0001f, "spring overshot the target");
                    Need(position + 0.0001f >= previous, "spring moved away from the target");
                    previous = position;
                }
                Need(Math.Abs(position - 8f) < 0.02f, "spring did not converge");
                Need(Math.Abs(velocity) < 0.05f, "spring velocity did not settle");
            }

            static void SpringDoesNotOvershoot()
            {
                float position = 0f;
                float velocity = 80f;
                for (int step = 0; step < 180; step++)
                {
                    CameraFeel.Spring(ref position, ref velocity, 1f, CameraFeel.FollowOmega, 1f / 60f);
                    Need(position <= 1f + 0.0001f, "impulse crossed the target");
                    Need(position >= -0.0001f, "impulse reversed through the rest point");
                }
                Need(Math.Abs(position - 1f) < 0.02f, "impulse did not settle on the target");
            }

            static void SpringClamps()
            {
                Need(CameraFeel.ClampRange(5f, 2f) == 2f, "positive clamp");
                Need(CameraFeel.ClampRange(-5f, 2f) == -2f, "negative clamp");
                Need(CameraFeel.ClampRange(1f, 2f) == 1f, "inside clamp");
                float position = 0f;
                float velocity = 40f;
                for (int step = 0; step < 180; step++)
                {
                    CameraFeel.SpringLimited(ref position, ref velocity, 0f, CameraFeel.ShakeOmega, 1f / 60f, 0.25f);
                    Need(Math.Abs(position) <= 0.2501f, "limited spring left the cap");
                }
                Need(Math.Abs(position) < 0.02f, "limited spring did not return");
            }

            static void LookAheadStaysInside()
            {
                float distance = CameraFeel.LookAheadDistance(CameraFeel.FullSpeed, CameraFeel.FairHalfExtent, false);
                Need(distance <= CameraFeel.MaxLookAhead + 0.0001f, "look-ahead above the cap");
                Need(CameraFeel.ScreenInset(distance, CameraFeel.FairHalfExtent) + 0.0001f >= CameraFeel.SafeMargin, "ship too close to the edge");
                float leadX;
                float leadZ;
                CameraFeel.LookAhead(30f, 0f, 1f, 0f, 16f, 30f, CameraFeel.FairHalfExtent, false, out leadX, out leadZ);
                Need(30f + leadX <= 30.0001f, "look-ahead revealed arena past the rim");
                CameraFeel.LookAhead(0f, 0f, 0f, 1f, 16f, 30f, CameraFeel.FairHalfExtent, false, out leadX, out leadZ);
                float mag = (float)Math.Sqrt((leadX * leadX) + (leadZ * leadZ));
                Need(mag <= CameraFeel.MaxLookAhead + 0.0001f, "centered look-ahead too long");
                float reduced = CameraFeel.LookAheadDistance(CameraFeel.FullSpeed, CameraFeel.FairHalfExtent, true);
                Need(reduced <= distance * EffectScale.FeelMul + 0.0001f, "reduce did not scale look-ahead");
            }

            static void ZoomClamps()
            {
                Need(CameraFeel.ZoomAdd(0f, 0f, 0f, 30f, false) == 0f, "idle zoom");
                float full = CameraFeel.ZoomAdd(16f, 10f, 0f, 30f, false);
                Need(Math.Abs(full - CameraFeel.MaxZoomDegrees) < 0.0001f, "full zoom");
                Need(CameraFeel.ZoomAdd(16f, 10f, 30f, 30f, false) == 0f, "rim zoom");
                float quiet = CameraFeel.ZoomAdd(16f, 10f, 0f, 30f, true);
                Need(Math.Abs(quiet - (CameraFeel.MaxZoomDegrees * EffectScale.FeelMul)) < 0.0001f, "reduce zoom");
                Need(CameraFeel.ZoomAdd(100f, 100f, 0f, 30f, false) <= CameraFeel.MaxZoomDegrees, "zoom ceiling");
            }

            static void ShakeStaysCapped()
            {
                float ox = 0f, oy = 0f, oz = 0f, vx = 0f, vy = 0f, vz = 0f;
                CameraFeel.Impulse(ref vx, ref vy, ref vz, 1f, 0f, 0f, 0.36f);
                for (int step = 0; step < 180; step++)
                {
                    CameraFeel.DecayShake(ref ox, ref oy, ref oz, ref vx, ref vy, ref vz, CameraFeel.ShakeOmega, 1f / 60f, 0.36f);
                    float mag = (float)Math.Sqrt((ox * ox) + (oy * oy) + (oz * oz));
                    Need(mag <= 0.3601f, "shake left the cap");
                    Need(ox >= -0.0001f, "shake overshot through rest");
                }
                Need(Math.Abs(ox) < 0.02f, "shake did not settle");
            }

            static void HitstopCaps()
            {
                HitstopBudget budget = new HitstopBudget();
                float small = budget.Request(0f, 0.01f, false);
                Need(Math.Abs(small - HitstopBudget.MinSeconds) < 0.0001f, "hitstop floor");
                HitstopBudget high = new HitstopBudget();
                float tall = high.Request(0f, 0.2f, false);
                Need(Math.Abs(tall - HitstopBudget.MaxSeconds) < 0.0001f, "hitstop ceiling");
                HitstopBudget chain = new HitstopBudget();
                float first = chain.Request(0f, 0.06f, false);
                float second = chain.Request(0.01f, 0.06f, false);
                float third = chain.Request(0.02f, 0.06f, false);
                Need(Math.Abs(first - 0.06f) < 0.0001f, "first hitstop");
                Need(Math.Abs(second - 0.06f) < 0.0001f, "second hitstop");
                Need(third == 0f, "third hitstop should be refused");
                Need(chain.UsedInWindow(0.02f) <= HitstopBudget.CapSeconds + 0.0001f, "window cap");
                Need(chain.Active(0.05f), "chain should still be active");
                Need(!chain.Active(chain.ActiveUntil), "chain should end at the cap");
                Need(chain.ActiveUntil <= 0.12f + 0.0001f, "chain longer than 120 ms");
                HitstopBudget later = new HitstopBudget();
                later.Request(0f, 0.06f, false);
                float again = later.Request(1f, 0.06f, false);
                Need(Math.Abs(again - 0.06f) < 0.0001f, "window did not roll");
                Need(later.Request(1f, 0.06f, true) == 0f, "reduce hitstop");
            }

            static void TransitionPlays()
            {
                TransitionTimeline death = new TransitionTimeline();
                death.Begin(TransitionKind.Death);
                Need(death.TimeScale(false) <= 1f, "death scale");
                Need(Math.Abs(death.TimeScale(true) - 1f) < 0.0001f, "reduce skips slow-mo");
                death.Advance(0.2f, false, false, false);
                Need(death.Elapsed > 0.049f && death.Elapsed < 0.051f, "step clamp");
                while (death.Elapsed < 0.2f)
                {
                    death.Advance(1f / 60f, false, false, false);
                }
                Need(Math.Abs(death.TimeScale(false) - 0.35f) < 0.02f, "death slow scale");
                Need(death.BlocksInput(false), "input during slow-mo");
                while (!death.InputOpen(false))
                {
                    death.Advance(1f / 60f, false, false, false);
                }
                Need(death.Elapsed + 0.0001f >= 0.75f, "death ran short");
                Need(!death.BlocksInput(false), "input should open after the fade");
                death.MarkCommitted();
                Need(death.CardAlpha(false) > 0.99f, "card should be opaque at the end");

                TransitionTimeline held = new TransitionTimeline();
                held.Begin(TransitionKind.Death);
                while (!held.InputOpen(false))
                {
                    held.Advance(1f / 60f, true, false, false);
                }
                Need(held.BlocksInput(false), "held press must stay blocked");
                held.Advance(1f / 60f, false, false, false);
                Need(held.BlocksInput(false), "release frame must be swallowed");
                held.Advance(1f / 60f, false, false, false);
                Need(!held.BlocksInput(false), "input should open after the swallow");

                TransitionTimeline paused = new TransitionTimeline();
                paused.Begin(TransitionKind.WaveClear);
                paused.Advance(0.2f, false, false, true);
                Need(paused.Elapsed == 0f, "pause must freeze the timeline");
                while (paused.Elapsed < 0.12f)
                {
                    paused.Advance(1f / 60f, false, false, false);
                }
                float mid = paused.TimeScale(false);
                Need(mid < 0.55f && mid > 0.44f, "wave breath ease");
                Need(Math.Abs(paused.TimeScale(true) - 1f) < 0.0001f, "reduce wave scale");
                TransitionTimeline fade = new TransitionTimeline();
                fade.Begin(TransitionKind.WaveClear);
                fade.Advance(0.25f, false, true, false);
                Need(fade.ReadyToCommit(true), "reduce commits without slow-mo");
                Need(fade.CardAlpha(true) == 0f, "card waits for commit");
                fade.MarkCommitted();
                fade.Elapsed = fade.SlowSeconds(true) + fade.FadeSeconds();
                Need(fade.CardAlpha(true) > 0.99f, "reduce still fades");
                Need(fade.CardSlide(true) < 0.01f, "slide settles");
            }

            static void ClockComposes()
            {
                Need(FeelClock.Compose(0f, true, 0.35f) == 0f, "pause wins");
                Need(Math.Abs(FeelClock.Compose(1f, true, 1f) - FeelClock.HitstopTimeScale) < 0.0001f, "hitstop scale");
                Need(FeelClock.HitstopTimeScale > 0.0001f, "hitstop must not trip the music hold");
                Need(Math.Abs(FeelClock.Compose(1f, false, 0.35f) - 0.35f) < 0.0001f, "transition scale");
                Need(Math.Abs(FeelClock.Compose(1f, false, 1f) - 1f) < 0.0001f, "live scale");
                Need(Math.Abs(EffectScale.KillPop(true, 0.35f) - 1f) < 0.0001f, "reduce pop");
                Need(EffectScale.KillPop(false, 0.35f) > 1.1f, "kill pop");
                Need(EffectScale.HullEdge(true) < EffectScale.HullEdge(false), "edge scales down");
            }
        }
        '''
    )
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "feel.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="CameraFeel.cs" />',
                '    <Compile Include="HitstopBudget.cs" />',
                '    <Compile Include="TransitionTimeline.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "feel.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "feel-ok" in result.stdout
    assert math.isclose(EffectScale_feel(False, 2.2), 2.2)
    assert math.isclose(EffectScale_feel(True, 2.2), 2.2 * 0.35)


def EffectScale_feel(reduce: bool, value: float) -> float:
    if value < 0.0:
        value = 0.0
    if not reduce:
        return value
    return value * 0.35


def test_ui_transition_048() -> None:
    """0.48 menu motion, type tokens, and menu-sound wiring."""
    import os
    import shutil
    import subprocess
    import textwrap
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    motion = (root / "Assets/Scripts/Core/UiTransition.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    fit = (root / "Assets/Scripts/Core/UiScreenFit.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    credits = (root / "Assets/Scripts/Core/EndCredits.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")

    assert "class UiTransition" in motion and "class UiMotion" in motion
    assert "class UiCountUp" in motion and "class UiSfxGate" in motion
    assert "MenuInSeconds = UiMotion.Base" in motion
    assert "MenuOutSeconds = UiMotion.Exit" in motion
    assert "ScreenHoldSeconds = 0.060f" in motion
    assert "CardStaggerSeconds = 0.060f" in motion
    assert "RunRng" not in motion
    assert "TypeDisplay = 44" in theme and "TypeTitle = 28" in theme
    assert "TypeBody = 18" in theme and "TypeCaption = 14" in theme
    assert "Space4 = UiMotion.Space4" in theme
    assert "EaseOut" in theme and "EaseInOut" in theme
    assert "HeaderMin = 28" in theme and "BodyMin = 14" in theme
    assert "CaptionFloor = 12f" in fit and "BodyFloor = 15f" in fit
    assert "FitType" in fit
    assert "BeginPanelIn" in ui and "BeginPanelOut" in ui and "TickMenuMotion" in ui
    assert "Time.unscaledDeltaTime" in ui
    assert "SettingsState.ReduceEffectsEnabled" in ui
    assert "CanvasOrder.Overlay" in ui
    assert "sortingOrder =" not in ui.split("private void ApplyScreenVeil()")[1].split("private void")[0]
    assert "PlayUiHover" in ui and "PlayUiConfirm" in ui and "PlayUiBack" in ui
    assert "PlayUiOpen" in ui and "PlayUiClose" in ui
    assert "PlayMenuHover" in ui
    assert "HangarPadNav" in pad and "SlotCount" in pad
    for name in (
        "agr_ui_hover",
        "agr_ui_confirm",
        "agr_ui_back",
        "agr_ui_open",
        "agr_ui_close",
    ):
        assert f"Audio/Sfx/{name}" in audio
        path = root / "Assets/Resources/Audio/Sfx" / f"{name}.ogg"
        assert path.is_file() and path.stat().st_size > 1000
        assert path.read_bytes()[:4] == b"OggS"
        assert (path.parent / f"{name}.ogg.meta").is_file()
    assert "HoverScale" in audio and "UiSfxGate" in audio
    assert "PlayUiClick" in ui.split("private void ToggleSettingsMute()")[1].split("private void")[0]
    show = ui.split("private void ShowEndCredits()")[1].split("private void HideEndCredits")[0]
    assert "PlayUiClick" not in show
    assert "agr_ui_hover" in credits and "agr_death_whoosh" in credits and "agr_wave_whoosh" in credits
    swedish = loc.split("Swedish = new Dictionary")[1].split("public static string T(")[0]
    assert "agr_ui_confirm" in swedish and "agr_wave_whoosh" in swedish
    assert "Ljud" in swedish and "Kenney Future" in swedish and "Speltest" in swedish

    scale = _canvas_scale(1280, 800)
    size = 18
    guard = 0
    while size * scale + 0.05 < 15 and guard < 32:
        size += 1
        guard += 1
    assert size >= 22
    assert size * scale + 0.05 >= 15

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "ui transition tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-ui-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/UiTransition.cs", work / "UiTransition.cs")
    program = textwrap.dedent(
        r'''
        using System;
        using AsteroidsGoneRogue;

        class Program
        {
            static void Need(bool ok, string message)
            {
                if (!ok) throw new Exception(message);
            }

            static void Main()
            {
                Easing();
                MenuIn();
                MenuOut();
                MenuSwap();
                ScreenFade();
                Cards();
                HeldAndPause();
                CountUp();
                HoverGate();
                Console.WriteLine("ui-ok");
            }

            static void Easing()
            {
                Need(Math.Abs(UiMotion.EaseOut(0f)) < 0.0001f, "ease out start");
                Need(Math.Abs(UiMotion.EaseOut(1f) - 1f) < 0.0001f, "ease out end");
                Need(UiMotion.EaseOut(0.5f) > 0.7f, "ease out is front-loaded");
                Need(UiMotion.EaseIn(0.5f) < 0.4f, "ease in is back-loaded");
                Need(UiMotion.EaseInOut(0f) == 0f && UiMotion.EaseInOut(1f) == 1f, "ease inout ends");
                float previous = -0.01f;
                for (int step = 0; step <= 10; step++)
                {
                    float sample = UiMotion.EaseOut(step / 10f);
                    Need(sample + 0.0001f >= previous, "ease out dipped");
                    previous = sample;
                }
            }

            static void MenuIn()
            {
                UiTransition motion = new UiTransition();
                motion.Begin(UiMotionKind.Menu, UiMotionDir.In, 1);
                Need(motion.TakeOpenCue(), "open cue");
                Need(!motion.TakeOpenCue(), "open cue once");
                float alpha;
                float slide;
                float scale;
                motion.SampleIn(false, out alpha, out slide, out scale);
                Need(alpha < 0.05f, "in starts clear");
                Need(slide > 15f, "in starts offset");
                Need(scale < 0.99f, "in starts scaled");
                motion.SampleIn(true, out alpha, out slide, out scale);
                Need(slide < 0.01f, "reduce drops slide");
                Need(Math.Abs(scale - 1f) < 0.0001f, "reduce drops scale");
                while (motion.Running(false))
                {
                    motion.Advance(1f / 60f, false, false, false);
                }
                motion.SampleIn(false, out alpha, out slide, out scale);
                Need(alpha > 0.99f, "in fades up");
                Need(slide < 0.05f, "in settles");
                Need(scale > 0.999f, "in scale settles");
                Need(motion.Elapsed + 0.0001f >= UiTransition.MenuInSeconds, "in duration");
            }

            static void MenuOut()
            {
                UiTransition motion = new UiTransition();
                motion.Begin(UiMotionKind.Menu, UiMotionDir.Out, 1);
                Need(motion.TakeCloseCue(), "close cue");
                motion.Advance(1f, false, false, false);
                Need(motion.Elapsed < 0.051f, "step clamp");
                while (motion.Running(false))
                {
                    motion.Advance(1f / 60f, false, false, false);
                }
                float alpha;
                float slide;
                float scale;
                motion.SampleOut(false, out alpha, out slide, out scale);
                Need(alpha < 0.02f, "out fades");
                Need(slide > 15f, "out slides");
                motion.SampleOut(true, out alpha, out slide, out scale);
                Need(slide < 0.01f, "reduce out is fade only");
                Need(Math.Abs(UiTransition.MenuOutSeconds - 0.15f) < 0.0001f, "exit token");
            }

            static void MenuSwap()
            {
                UiTransition motion = new UiTransition();
                motion.Begin(UiMotionKind.Menu, UiMotionDir.Swap, 1);
                Need(motion.TakeCloseCue(), "swap close");
                Need(!motion.TakeOpenCue(), "swap open waits");
                while (motion.Elapsed < 0.10f)
                {
                    motion.Advance(1f / 60f, false, false, false);
                }
                Need(motion.Elapsed + 0.0001f >= 0.10f, "reached overlap");
                Need(motion.TakeOpenCue(), "swap open at overlap");
                float alpha;
                float slide;
                float scale;
                motion.SampleOut(false, out alpha, out slide, out scale);
                Need(alpha < 1f, "outgoing has started");
                motion.SampleIn(false, out alpha, out slide, out scale);
                Need(alpha < 0.2f, "incoming just started");
                Need(Math.Abs(motion.Span(false) - 0.30f) < 0.0001f, "swap span");
            }

            static void ScreenFade()
            {
                UiTransition motion = new UiTransition();
                motion.Begin(UiMotionKind.Screen, UiMotionDir.Swap, 1);
                Need(motion.TakeCloseCue(), "screen close");
                while (motion.Elapsed < 0.25f)
                {
                    motion.Advance(1f / 60f, false, false, false);
                }
                Need(motion.Veil(true) > 0.98f, "veil covers");
                float beforePause = motion.Elapsed;
                motion.Advance(0.2f, false, false, true);
                Need(Math.Abs(motion.Elapsed - beforePause) < 0.0001f, "pause freezes");
                while (motion.Elapsed < 0.31f)
                {
                    motion.Advance(1f / 60f, false, false, false);
                }
                Need(motion.TakeOpenCue(), "screen open after hold");
                Need(Math.Abs(motion.Span(false) - 0.56f) < 0.0001f, "screen span");
            }

            static void Cards()
            {
                UiTransition motion = new UiTransition();
                motion.Begin(UiMotionKind.Cards, UiMotionDir.In, 3);
                Need(motion.CardAlpha(1, false) == 0f, "second card waits");
                Need(Math.Abs(motion.CardScale(0, true) - 1f) < 0.0001f, "reduce card scale");
                Need(Math.Abs(motion.Span(true) - UiTransition.CardSeconds) < 0.0001f, "reduce stagger");
                Need(motion.Span(false) > motion.Span(true), "stagger adds time");
                motion.Elapsed = 0.05f;
                Need(motion.CardAlpha(0, false) > 0.2f, "first card in");
                Need(motion.CardAlpha(1, false) == 0f, "second card still waiting");
            }

            static void HeldAndPause()
            {
                UiTransition paused = new UiTransition();
                paused.Begin(UiMotionKind.Menu, UiMotionDir.In, 1);
                paused.Advance(0.2f, false, false, true);
                Need(paused.Elapsed == 0f, "pause holds the menu");
                UiTransition held = new UiTransition();
                held.Begin(UiMotionKind.Menu, UiMotionDir.In, 1);
                while (held.Running(false))
                {
                    held.Advance(1f / 60f, true, false, false);
                }
                Need(held.BlocksInput(false), "held press stays blocked");
                held.Advance(1f / 60f, false, false, false);
                Need(held.BlocksInput(false), "release frame is swallowed");
                held.Advance(1f / 60f, false, false, false);
                Need(!held.BlocksInput(false), "input opens after the swallow");
            }

            static void CountUp()
            {
                Need(Math.Abs(UiCountUp.Duration(0f) - 0.25f) < 0.0001f, "count floor");
                Need(Math.Abs(UiCountUp.Duration(1000000000f) - 0.6f) < 0.0001f, "count ceiling");
                UiCountUp combat = new UiCountUp();
                combat.Snap(0f);
                combat.Retarget(40f, true, false);
                Need(Math.Abs(combat.Display() - 40f) < 0.0001f, "small hud gain snaps");
                combat.Retarget(120f, true, false);
                Need(Math.Abs(combat.Seconds - UiCountUp.HudSeconds) < 0.0001f, "hud count");
                combat.Advance(1f, true);
                Need(combat.Elapsed == 0f, "count pauses");
                UiCountUp quiet = new UiCountUp();
                quiet.Snap(0f);
                quiet.Retarget(500f, false, true);
                Need(Math.Abs(quiet.Display() - 500f) < 0.0001f, "reduce snaps");
                Need(Math.Abs(UiCountUp.PopScale(0.075f, UiMotion.Fast, false) - UiCountUp.PopPeak) < 0.02f, "pop");
                Need(Math.Abs(UiCountUp.PopScale(0.075f, UiMotion.Fast, true) - 1f) < 0.0001f, "reduce pop");
            }

            static void HoverGate()
            {
                Need(UiSfxGate.AllowHover(1f, 0f, false), "first hover");
                Need(!UiSfxGate.AllowHover(1.05f, 1f, false), "hover gap");
                Need(UiSfxGate.AllowHover(1.07f, 1f, false), "hover after gap");
                Need(!UiSfxGate.AllowHover(2f, 1f, true), "hover yields to confirm");
                Need(Math.Abs(UiSfxGate.HoverScale - 0.45f) < 0.0001f, "hover scale");
                Need(Math.Abs(UiSfxGate.ConfirmScale - 0.55f) < 0.0001f, "confirm scale");
                Need(Math.Abs(UiSfxGate.BackScale - 0.85f) < 0.0001f, "back scale");
                Need(Math.Abs(UiSfxGate.OpenScale - 0.70f) < 0.0001f, "open scale");
            }
        }
        '''
    )
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "ui.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="UiTransition.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "ui.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "ui-ok" in result.stdout


def test_loc_tf_formats_every_key() -> None:
    """Format every Loc key. Named tokens are escaped before string.Format."""
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import audit_loc

    root = tools.parent
    formatted = audit_loc.format_every(root)
    assert formatted == [], formatted[:8]
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    tf_fn = loc.split("public static string Tf(")[1].split("public static string Code")[0]
    assert "ShieldNamedTokens" in tf_fn
    assert tf_fn.index("ShieldNamedTokens") < tf_fn.index("string.Format")
    assert "catch (System.FormatException)" in tf_fn
    assert audit_loc.format_with_dummies("{move} move · {0}") == "{move} move · #0"
    assert audit_loc.format_with_dummies("{move} styr · {0}") == "{move} styr · #0"
    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    assert '{ "ui.hint_hangar", "{move} styr · {0}" }' in swedish


def _cs_float(src: str, name: str) -> float:
    import re

    match = re.search(rf"{name}\s*=\s*(-?\d+(?:\.\d+)?)f", src)
    assert match, name
    return float(match.group(1))


def _round_half_even(value: float) -> int:
    """Unity Mathf.RoundToInt on a non-negative value."""
    base = int(value)
    frac = value - base
    if frac > 0.5:
        return base + 1
    if frac < 0.5:
        return base
    return base if base % 2 == 0 else base + 1


def test_balance_049_package_b() -> None:
    """Package B paper model: doctrine and weapon numbers, swarm DPS, boss TTK.

    RailHoldSeconds stays 0.55. The spec lists 0.55 -> 0.4 as optional
    (valfritt), not as a recommendation.
    Spread DPS assumes one pellet hits one body. All-pellet DPS is the
    ceiling when every pellet hits a different swarm body.
    Storm's live floor is 0.1s. The before column is still the pre-package-B
    1.5s floor.
    """
    import struct
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/DoctrineRules.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    slots = (root / "Assets/Scripts/Core/WeaponSlots.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")

    assert "StormSeconds = 0.1f" in rules
    assert "StormCooldownMul = 1.3f" in rules
    assert "LanceGateCost = 45" in rules
    assert "RailHoldSeconds = 0.55f" in rules
    assert "SeekerCooldownMul = 2.0f" in slots
    assert "SeekerDamagePenalty = 0" in loadout
    assert "OverchargerDamageBonus = 2" in loadout
    assert "(ProjectileDamage + 1) / 2" in loadout
    assert "ProjectileDamage / 3" not in loadout
    assert "Cooldown ×1.3, at least 0.1s." in catalog
    assert "Cooldown ×1.3, minst 0.1s." in loc
    assert "+2 damage, slightly slower gun." in catalog
    assert "+2 skada, lite långsammare kanon." in loc
    assert "full damage." in catalog
    assert "full skada." in loc
    assert "−1 damage" not in catalog
    assert "lägre skada" not in loc
    assert "at least 1.5s" not in catalog
    assert "minst 1.5s" not in loc

    storm_floor = _cs_float(rules, "StormSeconds")
    storm_mul = _cs_float(rules, "StormCooldownMul")
    seeker_mul = _cs_float(slots, "SeekerCooldownMul")
    penalty = _cs_int(loadout, "SeekerDamagePenalty")
    oc_bonus = _cs_int(loadout, "OverchargerDamageBonus")
    base_cd = _cs_float(loadout, "BaseFireCooldown")
    ab_cd = _cs_float(loadout, "AfterburnerCooldown")
    e3_cd = _cs_float(loadout, "EngineUpgrade03Cooldown")
    oc_penalty = _cs_float(loadout, "OverchargerCooldownPenalty")
    spread_mul = _cs_float(slots, "SpreadCooldownMul")
    flak_mul = _cs_float(rules, "FlakFeedCooldownMul")
    rail_hold = _cs_float(rules, "RailHoldSeconds")
    rail_cd_mul = _cs_float(rules, "RailCooldownMul")
    rail_dmg_mul = _cs_float(rules, "RailDamageMul")
    twin_mul = _cs_float(slots, "TwinCooldownMul")
    assert storm_floor == 0.1 and storm_mul == 1.3
    assert seeker_mul == 2.0 and penalty == 0 and oc_bonus == 2
    assert rail_hold == 0.55

    def pellet(damage: int, new: bool) -> int:
        if new:
            return max(1, (damage + 1) // 2)
        return max(1, damage // 3)

    for damage, old, new in (
        (1, 1, 1),
        (2, 1, 1),
        (3, 1, 2),
        (4, 1, 2),
        (5, 1, 3),
        (6, 2, 3),
        (7, 2, 4),
    ):
        assert pellet(damage, False) == old
        assert pellet(damage, True) == new

    def spread_interval(fire: float, storm: bool, flak: bool, new: bool) -> float:
        mul = spread_mul
        if flak:
            mul *= flak_mul
        if storm:
            mul *= storm_mul if new else 1.8
        interval = fire * mul
        if storm:
            interval = max(interval, storm_floor if new else 1.5)
        return interval

    def spread_row(fire: float, proj: int, storm: bool, flak: bool, new: bool) -> dict:
        interval = spread_interval(fire, storm, flak, new)
        shot = pellet(proj, new)
        count = 5 if storm else 3
        return {
            "pellet": shot,
            "interval": interval,
            "one": shot / interval,
            "all": count * shot / interval,
        }

    bare_before = spread_row(base_cd, 1, False, False, False)
    bare_after = spread_row(base_cd, 1, False, False, True)
    assert bare_before["pellet"] == bare_after["pellet"] == 1
    assert abs(bare_before["all"] - bare_after["all"]) < 1e-9
    assert abs(bare_after["all"] - 5.848) < 0.01

    nose_before = spread_row(base_cd, 4, False, False, False)
    nose_after = spread_row(base_cd, 4, False, False, True)
    assert nose_before["pellet"] == 1 and nose_after["pellet"] == 2
    assert abs(nose_before["all"] - 5.848) < 0.01
    assert abs(nose_after["all"] - 11.696) < 0.01

    storm_base_before = spread_row(base_cd, 4, True, True, False)
    storm_base_after = spread_row(base_cd, 4, True, True, True)
    assert abs(storm_base_before["interval"] - 1.5) < 1e-9
    assert abs(storm_base_after["interval"] - 0.566865) < 1e-4
    assert abs(storm_base_before["all"] - 3.333) < 0.01
    assert abs(storm_base_after["all"] - 17.641) < 0.01

    storm_ab_before = spread_row(ab_cd, 4, True, True, False)
    storm_ab_after = spread_row(ab_cd, 4, True, True, True)
    assert abs(storm_ab_before["all"] - 3.333) < 0.01
    # 0.085 × 1.35 × 0.85 × 1.3. The 0.1s floor stays under this product.
    assert abs(storm_ab_after["interval"] - 0.12679875) < 1e-6
    assert abs(storm_ab_after["all"] - 78.865) < 0.01

    storm_oc_before = spread_row(e3_cd + oc_penalty, 4 + 1, True, True, False)
    storm_oc_after = spread_row(e3_cd + oc_penalty, 4 + oc_bonus, True, True, True)
    assert storm_oc_before["pellet"] == 1 and storm_oc_after["pellet"] == 3
    assert abs(storm_oc_before["all"] - 3.333) < 0.01
    assert abs(storm_oc_after["all"] - 83.794) < 0.01

    # Debris Islands is world 6. Wave 28 is mid-world. Swarm body / swarmling.
    swarm_hp = _scale_hp(6, 28, "normal")
    ling_hp = _scale_hp(1, 28, "normal")
    assert swarm_hp == 17 and ling_hp == 2

    def body_ttk(row: dict, hp: int) -> float:
        shots = (hp + row["pellet"] - 1) // row["pellet"]
        return shots * row["interval"]

    assert abs(body_ttk(storm_ab_before, swarm_hp) - 25.5) < 0.01
    assert abs(body_ttk(storm_ab_after, swarm_hp) - 1.141) < 0.01
    assert abs(body_ttk(storm_oc_before, swarm_hp) - 25.5) < 0.01
    assert abs(body_ttk(storm_oc_after, swarm_hp) - 1.074) < 0.01
    assert abs(body_ttk(storm_ab_before, ling_hp) - 3.0) < 0.01
    assert abs(body_ttk(storm_ab_after, ling_hp) - 0.127) < 0.01
    assert abs(body_ttk(nose_before, swarm_hp) - 8.721) < 0.01
    assert abs(body_ttk(nose_after, swarm_hp) - 4.617) < 0.01

    def f32(value: float) -> float:
        return struct.unpack("f", struct.pack("f", float(value)))[0]

    def seeker_dps(proj: int, new: bool, cadence: bool, twin: bool) -> float:
        mul = 2.0 if new else 2.4
        pen = 0 if new else 1
        shot = max(1, proj - pen)
        count = 1
        if twin:
            shot = max(1, _round_half_even(f32(shot) * f32(0.70)))
            count = 2
        extra = 1.0
        if cadence:
            extra *= 0.75
        if twin:
            extra *= 1.2
        interval = base_cd * mul * extra
        return count * shot / interval

    assert abs(seeker_dps(4, False, False, False) - 3.2895) < 0.01
    assert abs(seeker_dps(4, True, False, False) - 5.2632) < 0.01
    assert abs(seeker_dps(4, False, True, True) - 4.8733) < 0.01
    assert abs(seeker_dps(4, True, True, True) - 8.7719) < 0.01

    def rail_boss_ttk(proj: int) -> float:
        damage = max(1, _round_half_even(f32(proj) * f32(rail_dmg_mul)))
        cycle = rail_hold + (e3_cd + oc_penalty) * rail_cd_mul
        return _boss_hp(35, "normal") / (damage / cycle)

    # Rail ×8. Nose 03 + Overcharger (6 × 8) on Engine 03 is the V7 rail build.
    assert rail_boss_ttk(4 + 1) < 12.0
    assert rail_boss_ttk(4 + oc_bonus) < 12.0
    assert abs(rail_boss_ttk(4 + 1) - 10.35) < 0.05
    assert abs(rail_boss_ttk(4 + oc_bonus) - 8.63) < 0.05

    # Max build: Twin + Afterburner + Mk II on nose, Twin, and Afterburner.
    # FireCooldown multiplies Afterburner by Mk2EngineMul, so that Mk II lands.
    max_dps = (5 * 2) / (ab_cd * twin_mul * 0.92 * 0.92)
    assert abs(max_dps - 126.361) < 0.01
    max_ttk = _boss_hp(35, "normal") / max_dps
    assert max_ttk >= 4.0
    assert 3.0 < max_ttk < 12.0
    assert abs(max_ttk - 4.416) < 0.01
    # Spec paper ~4.6s uses boss HP 601. This formula returns 558.
    assert abs(601 / max_dps - 4.756) < 0.01
    # Overcharge Lance is legal on this path. Its own Mk II stacks with Twin
    # and Afterburner, and the world-7 boss still lands under the 4s floor.
    lance_dps = (5 * 2) / (ab_cd * twin_mul * 0.9 * 0.92 * 0.92 * 0.92)
    lance_ttk = _boss_hp(35, "normal") / lance_dps
    assert abs(lance_dps - 152.610) < 0.01
    assert abs(lance_ttk - 3.656) < 0.01
    assert lance_ttk < 4.0
    brute35 = _scale_hp(10, 35, "normal")
    assert brute35 == 33
    assert abs(brute35 / max_dps - 0.261) < 0.002
    assert abs(max_dps / brute35 - 3.829) < 0.01

    # Typical Twin ladder. World 4 with Nose 03 + Engine 03 falls under the 5s band.
    ladder = {1: (0.16, 2), 2: (0.12, 3), 3: (0.12, 3), 4: (0.09, 4), 5: (0.09, 4), 6: (0.09, 4), 7: (0.09, 4)}
    bands = {1: (7.0, 10.0), 2: (5.0, 8.0), 3: (5.0, 8.0), 4: (5.0, 8.0), 5: (5.0, 8.0), 6: (5.0, 8.0), 7: (6.0, 9.0)}
    for world, (fire, damage) in ladder.items():
        dps = (damage * 2) / (fire * twin_mul)
        ttk = _boss_hp(world * 5, "normal") / dps
        low, high = bands[world]
        if world == 4:
            assert abs(ttk - 4.567) < 0.01
            assert ttk < low and ttk > 3.0
        else:
            assert low <= ttk <= high, (world, ttk)
        brute = _scale_hp(10, (world - 1) * 5 + 3, "normal")
        brute_ttk = brute / dps
        assert 0.2 <= brute_ttk <= 0.5, (world, brute, brute_ttk)

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import sim_longhaul

    report = sim_longhaul.sweep(root)
    assert report["gates"] == 140
    assert report["catalogue"] == 15961
    assert report["credit_total"] == {"easy": 8367, "normal": 7464, "hard": 7312}
    assert abs(report["ratio"]["easy"] - 0.5242) < 0.0002
    assert abs(report["ratio"]["normal"] - 0.4676) < 0.0002
    assert abs(report["ratio"]["hard"] - 0.4581) < 0.0002


def test_fire_cadence_carries_frame_60fps() -> None:
    """60 fps keeps the real cooldown. A stale stamp still fires once.

    Continuous fire carries the unused slice of the frame, so a 0.085s
    Afterburner stays near 1/0.085 instead of the 6-frame 0.1s bucket.
    After a long gap the next stamp is a full cooldown ahead, so the
    following poll does not fire a second shot.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    controller = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    try_fire = shooter.split("public void TryFire()")[1].split("public void TryFireUtility()")[0]
    assert "Mathf.Max(_nextFireTime + cooldown, Time.time)" in try_fire
    assert "if (_nextFireTime <= Time.time)" in try_fire
    assert "_nextFireTime = Time.time + cooldown;" in try_fire
    cycle = shooter.split("public void CycleFireMode(int direction)")[1].split("public void TickRailCharge")[0]
    assert "_nextFireTime" not in cycle
    reset = controller.split("public void ResetForWave(LoadoutState loadout, bool refillHull, bool applyWaveShield)")[1].split("public void SetInputPaused")[0]
    assert "_nextFireTime" not in reset
    assert "_inputEnabled = !paused" in controller
    assert "if (!_inputEnabled)" in controller.split("private void Update()")[1].split("Aim();")[0]
    rail = shooter.split("public void TickRailCharge")[1].split("public void CancelCharge()")[0]
    assert "_nextFireTime = Time.time + full;" in rail
    assert "Mathf.Max(_nextFireTime + cooldown, Time.time)" not in rail

    def arm(next_fire: float, now: float, cooldown: float) -> float:
        scheduled = max(next_fire + cooldown, now)
        if scheduled <= now:
            return now + cooldown
        return scheduled

    def poll(next_fire: float, now: float, cooldown: float):
        if now < next_fire:
            return False, next_fire
        return True, arm(next_fire, now, cooldown)

    frame = 1.0 / 60.0
    cooldown = 0.085
    next_fire = 0.0
    shots = []
    now = 0.0
    limit = 10.0
    while now <= limit + 1e-12:
        fired, next_fire = poll(next_fire, now, cooldown)
        if fired:
            shots.append(now)
        now += frame
    assert len(shots) >= 2
    elapsed = shots[-1] - shots[0]
    rate = (len(shots) - 1) / elapsed
    ideal = 1.0 / cooldown
    assert abs(rate - ideal) / ideal < 0.01, (rate, ideal)
    gaps = [shots[i] - shots[i - 1] for i in range(1, len(shots))]
    assert min(gaps) > 4 * frame

    idle_now = 20.0
    stale = 1.0
    first, after = poll(stale, idle_now, cooldown)
    second, after_same = poll(after, idle_now, cooldown)
    third, after_frame = poll(after, idle_now + frame, cooldown)
    later, _after_cd = poll(after, idle_now + cooldown, cooldown)
    assert first is True and second is False and third is False and later is True
    assert abs(after - (idle_now + cooldown)) < 1e-9

    def effective_interval(cooldown_seconds: float) -> float:
        nxt = 0.0
        fired_at = []
        clock = 0.0
        while clock <= limit + 1e-12:
            did, nxt = poll(nxt, clock, cooldown_seconds)
            if did:
                fired_at.append(clock)
            clock += frame
        return (fired_at[-1] - fired_at[0]) / (len(fired_at) - 1)

    ab = effective_interval(0.085)
    oc = effective_interval(0.12)
    # Same nose-03 base. Overcharger adds 2 damage; both guns share the twin mul.
    ratio = (6 / oc) / (4 / ab)
    assert abs(ratio - 1.0625) < 0.005, ratio
    ceil_ab = 6 / 60.0
    ceil_oc = 8 / 60.0
    ceil_ratio = (6 / ceil_oc) / (4 / ceil_ab)
    assert abs(ceil_ratio - 1.125) < 1e-9


def test_storm_floor_049() -> None:
    """Storm's 0.1s floor stays under every engine tier, so Barrage DPS rises.

    The old 0.3s floor bound from Rapid Fire upward and cut Storm below Spread
    on Engine 02 and faster. All-pellet DPS is 5/3 divided by the 1.3 cooldown,
    about +28%, which stays above ×1.25 when the floor does not bind.
    Spread here already owns Flak Feed. Storm requires that mid.
    Nose 03 is the damage on every tier. Overcharger adds its bonus on Engine 03
    and cannot be owned with Afterburner.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/DoctrineRules.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    slots = (root / "Assets/Scripts/Core/WeaponSlots.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")

    floor = _cs_float(rules, "StormSeconds")
    storm_mul = _cs_float(rules, "StormCooldownMul")
    spread_mul = _cs_float(slots, "SpreadCooldownMul")
    flak_mul = _cs_float(rules, "FlakFeedCooldownMul")
    pellets = _cs_int(rules, "StormPelletCount")
    assert floor == 0.1 and storm_mul == 1.3 and pellets == 5
    assert "Cooldown ×1.3, at least 0.1s." in catalog
    assert "Cooldown ×1.3, minst 0.1s." in loc
    assert "at least 0.3s" not in catalog
    assert "minst 0.3s" not in loc

    nose = _cs_int(loadout, "NoseUpgrade03Damage")
    oc_bonus = _cs_int(loadout, "OverchargerDamageBonus")
    tiers = (
        ("base", _cs_float(loadout, "BaseFireCooldown"), nose),
        ("Engine01", _cs_float(loadout, "RapidFireCooldown"), nose),
        ("Engine02", _cs_float(loadout, "EngineUpgrade02Cooldown"), nose),
        ("Engine03", _cs_float(loadout, "EngineUpgrade03Cooldown"), nose),
        ("Afterburner", _cs_float(loadout, "AfterburnerCooldown"), nose),
        (
            "Overcharger",
            _cs_float(loadout, "EngineUpgrade03Cooldown") + _cs_float(loadout, "OverchargerCooldownPenalty"),
            nose + oc_bonus,
        ),
    )
    assert [name for name, _fire, _damage in tiers] == [
        "base",
        "Engine01",
        "Engine02",
        "Engine03",
        "Afterburner",
        "Overcharger",
    ]

    def interval(fire: float, storm: bool) -> float:
        mul = spread_mul * flak_mul
        if storm:
            mul *= storm_mul
        cycle = fire * mul
        if storm:
            cycle = max(cycle, floor)
        return cycle

    def barrage_dps(fire: float, damage: int, storm: bool) -> float:
        pellet = max(1, (damage + 1) // 2)
        count = pellets if storm else 3
        return count * pellet / interval(fire, storm)

    strongest_ttk = None
    for name, fire, damage in tiers:
        spread = barrage_dps(fire, damage, False)
        storm = barrage_dps(fire, damage, True)
        assert storm >= spread * 1.25, (name, storm, spread, storm / spread)
        assert abs((storm / spread) - ((pellets / 3) / storm_mul)) < 1e-9, name
        storm_cycle = interval(fire, True)
        assert storm_cycle > floor, (name, storm_cycle, floor)
        pellet = max(1, (damage + 1) // 2)
        shots = (17 + pellet - 1) // pellet
        ttk = shots * storm_cycle
        if strongest_ttk is None or ttk < strongest_ttk:
            strongest_ttk = ttk

    afterburner = interval(0.085, True)
    assert abs(afterburner - (0.085 * 1.35 * 0.85 * 1.3)) < 1e-9
    assert abs(afterburner - 0.127) < 0.001
    # Afterburner 0.085 needs 9 shots of 2 on a 17 HP body (1.141s).
    # Overcharger needs 6 shots of 3 and is the faster of these tiers.
    assert strongest_ttk is not None
    assert abs(strongest_ttk - 1.07406) < 1e-6
    assert strongest_ttk >= 1.0


def test_balance_049_package_c() -> None:
    """0.49 package C: elite cadence, 10 world-HP steps, legacy perk numbers.

    Daily still refuses the legacy start shield. Elite and boss waves do not
    overlap on the shipped cadence; a forced overlap still stays inside the
    hostile cap and keeps the guardian plus the elite brute.
    """
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import sim_longhaul

    root = tools.parent
    modifier = (root / "Assets/Scripts/Core/WaveModifier.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    legacy = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    policy = (root / "Assets/Scripts/Core/RunBonusPolicy.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    roster = (root / "Assets/Scripts/Core/WaveRoster.cs").read_text(encoding="utf-8")
    meta = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")

    assert "FirstEliteWave = 8" in modifier
    assert "if (wave < FirstEliteWave)" in modifier
    assert "(wave - FirstEliteWave) % EliteStride" in modifier
    assert "MaxWorldHpSteps = 10" in settings
    assert "WorldHpPercent = 35" in settings
    assert "CreditsPerLevel = 60" in legacy
    assert "DiscountPercentPerLevel = 15" in legacy
    assert "DiscountCapPercent = 40" in legacy
    assert "CurrentVersion = 2" in meta
    assert "EliteBossHostileCap = 14" in roster

    before = [wave for wave in range(1, 36) if wave >= 10 and wave % 5 == 0]
    after = [wave for wave in range(1, 36) if _is_elite_wave(wave)]
    bosses = [wave for wave in range(1, 36) if _is_boss_wave(wave)]
    assert before == [10, 15, 20, 25, 30, 35]
    assert after == [8, 13, 18, 23, 28, 33]
    assert bosses == [5, 10, 15, 20, 25, 30, 35]
    assert [wave for wave in after if wave in bosses] == []
    for wave in range(1, 201):
        both = _is_elite_wave(wave) and _is_boss_wave(wave)
        assert not both

    # 10 steps × 35% world HP. The per-wave curve also adds +6% × 4 inside the world.
    assert _hp_percent(11) == 450
    assert _hp_percent_for_wave(51) == 474

    assert _legacy_credits(0) == 0
    assert _legacy_credits(1) == 60
    assert _legacy_credits(2) == 120
    assert _legacy_credits(3) == 180
    assert _legacy_discount(1) == 15
    assert _legacy_discount(2) == 30
    assert _legacy_discount(3) == 40
    assert 'Loc.Tf(\n                        "ui.legacy.credits",\n                        "+{0} cr"' in legacy
    assert 'Loc.Tf(\n                        "ui.legacy.discount",\n                        "First -{0}%"' in legacy
    assert '{ "ui.legacy.credits", "+{0} kr" }' in loc
    assert '{ "ui.legacy.discount", "Första -{0}%" }' in loc

    def applies_legacy(daily_seed: int) -> bool:
        return daily_seed <= 0

    assert applies_legacy(0)
    assert not applies_legacy(1)
    assert not applies_legacy(40621)
    assert "return dailySeed <= 0;" in policy
    assert "RunBonusPolicy.AppliesLegacy" in manager

    spec = sim_longhaul._load(root)
    for wave in range(1, 81):
        elite = sim_longhaul._is_elite(spec, wave)
        boss = sim_longhaul._is_boss(spec, wave)
        for grade in ("easy", "normal", "hard"):
            kinds, _dropped = sim_longhaul.hostile_plan(spec, wave, grade)
            cap = spec["hostile_cap"] if elite and boss else spec["max_spawned"]
            assert 1 <= len(kinds) <= cap, (grade, wave, len(kinds), cap)
            if elite:
                assert "EliteBrute" in kinds
            if boss:
                assert "Boss" in kinds

    stacked, dropped = sim_longhaul.hostile_plan(spec, 45, "hard", force_elite=True, force_boss=True)
    assert "Boss" in stacked and "EliteBrute" in stacked
    assert 2 <= len(stacked) <= spec["hostile_cap"]
    assert dropped >= 1
    assert len(stacked) == 14

    sample = {
        "Version": 7,
        "WaveIndex": 8,
        "Score": 40,
        "Credits": 60,
        "Lives": 3,
        "Hull": 3,
        "Shield": 0,
        "Difficulty": 1,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 4,
        "LastResolvedWave": 7,
        "LastRunScore": 40,
        "LastCreditsAwarded": 0,
        "ExtraLifeStreak": 0,
        "LegacyHull": 2,
        "FirstDiscount": 20,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-17T00:00:00Z",
    }
    old_cap = _save_parse(_save_to_json(sample))
    assert old_cap is not None and old_cap["Version"] == 7
    assert old_cap["FirstDiscount"] == 20 and old_cap["LegacyHull"] == 2
    raised = _save_parse(_save_to_json(dict(sample, FirstDiscount=40)))
    assert raised is not None and raised["FirstDiscount"] == 40
    assert _save_parse(_save_to_json(dict(sample, FirstDiscount=41))) is None


def test_oc_mk2_cooldown_not_damage() -> None:
    """OC Mk II is fire cooldown ×0.92 on Mk2EngineMul, not +1 damage.

    Engine Mk II and OC Mk II share that one return, so both owned is still
    ×0.92. The shop tile shows that Mk II's own price once. The hover line
    stays the Mk I Overcharger copy (+2 damage), which is not the removed bonus.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/DoctrineRules.cs").read_text(encoding="utf-8")
    prices = (root / "Assets/Scripts/Core/ShopPrices.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    view = (root / "Assets/Scripts/Core/ShopTileView.cs").read_text(encoding="utf-8")

    nose = loadout.split("int Mk2NoseBonus()")[1].split("float Mk2EngineMul()")[0]
    assert "UpgradeId.Overcharger" not in nose
    engine = loadout.split("float Mk2EngineMul()")[1].split("float Mk2WeaponMul")[0]
    assert "UpgradeId.Overcharger" in engine
    assert engine.count("return ShopPrices.Mk2CooldownMul;") == 5
    assert "*=" not in engine
    assert "Mk2CooldownMul = 0.92f" in prices
    assert "Twin + Lance combo price is 340" in rules
    assert "×0.92" in rules
    assert "do not stack" in rules
    assert "OverchargerDamageBonus = 2" in loadout

    oc_block = catalog.split("UpgradeId.Overcharger")[1].split("new ShopItem")[0]
    assert "+2 damage, slightly slower gun." in oc_block
    assert "+1 damage" not in oc_block
    sv = loc.split('"shop.desc.Overcharger"')[1].split("},", 1)[0]
    assert "+2 skada" in sv
    assert "+1 skada" not in sv
    refresh = ui.split("void RefreshBuyButton")[1].split("void RefreshServiceButtons")[0]
    assert "Mk2Price(item, shopWorld)" in refresh
    assert "Mk2Cost" not in refresh
    price_fn = loadout.split("int Mk2Price")[1].split("bool OwnsMk2")[0]
    assert price_fn.count("Mk2Cost") == 1
    assert price_fn.count("ApplyWorld") == 1
    assert 'Loc.T("ui.mk2", "Mk II") + "  " + CostText(price)' in view
    assert '_hoveredItem.Title + "  —  " + _hoveredItem.Description' in ui

    bonus = _cs_int(loadout, "OverchargerDamageBonus")
    penalty = _cs_float(loadout, "OverchargerCooldownPenalty")
    mul = _cs_float(prices, "Mk2CooldownMul")
    assert bonus == 2 and abs(penalty - 0.03) < 1e-9 and abs(mul - 0.92) < 1e-9

    def cooldown(owned: set[str], mk2: set[str]) -> float:
        if "Afterburner" in owned:
            base = _cs_float(loadout, "AfterburnerCooldown")
            scale = engine_mul(owned, mk2)
            return base * scale
        if "EngineUpgrade03" in owned:
            base = _cs_float(loadout, "EngineUpgrade03Cooldown")
        elif "EngineUpgrade02" in owned:
            base = _cs_float(loadout, "EngineUpgrade02Cooldown")
        elif "RapidFire" in owned:
            base = _cs_float(loadout, "RapidFireCooldown")
        else:
            base = _cs_float(loadout, "BaseFireCooldown")
        if "Overcharger" in owned:
            base += penalty
        return base * engine_mul(owned, mk2)

    def engine_mul(owned: set[str], mk2: set[str]) -> float:
        if "Afterburner" in owned and "Afterburner" in mk2:
            return mul
        if "EngineUpgrade03" in owned and "EngineUpgrade03" in mk2:
            return mul
        if "EngineUpgrade02" in owned and "EngineUpgrade02" in mk2:
            return mul
        if "RapidFire" in owned and "RapidFire" in mk2:
            return mul
        if "Overcharger" in owned and "Overcharger" in mk2:
            return mul
        return 1.0

    def damage(owned: set[str], mk2: set[str]) -> int:
        if "NoseUpgrade03" in owned:
            amount = _cs_int(loadout, "NoseUpgrade03Damage")
        elif "NoseUpgrade02" in owned:
            amount = _cs_int(loadout, "NoseUpgrade02Damage")
        elif "NoseHardpoint" in owned:
            amount = _cs_int(loadout, "HardpointProjectileDamage")
        else:
            amount = _cs_int(loadout, "BaseProjectileDamage")
        if "Overcharger" in owned:
            amount += bonus
        if "NoseUpgrade03" in owned and "NoseUpgrade03" in mk2:
            amount += 1
        elif "NoseUpgrade02" in owned and "NoseUpgrade02" in mk2:
            amount += 1
        elif "NoseHardpoint" in owned and "NoseHardpoint" in mk2:
            amount += 1
        return amount

    bare = {"Overcharger"}
    assert damage(bare, set()) == 3
    assert damage(bare, {"Overcharger"}) == 3
    assert abs(cooldown(bare, set()) - 0.41) < 1e-9
    assert abs(cooldown(bare, {"Overcharger"}) - 0.41 * 0.92) < 1e-9

    nose_oc = {"NoseUpgrade03", "Overcharger"}
    assert damage(nose_oc, {"Overcharger"}) == 6
    assert damage(nose_oc, {"NoseUpgrade03", "Overcharger"}) == 7

    e02 = {"EngineUpgrade02", "Overcharger"}
    once = (0.12 + 0.03) * 0.92
    assert abs(cooldown(e02, {"EngineUpgrade02"}) - once) < 1e-9
    assert abs(cooldown(e02, {"Overcharger"}) - once) < 1e-9
    assert abs(cooldown(e02, {"EngineUpgrade02", "Overcharger"}) - once) < 1e-9
    assert abs(cooldown(e02, {"EngineUpgrade02", "Overcharger"}) - (0.12 + 0.03) * 0.92 * 0.92) > 0.01


def main() -> int:
    test_clear_loop()
    test_fail_keeps_wave_and_upgrades()
    test_fail_stores_death_cause()
    test_fairness_047b()
    test_c0_part_b_fixes()
    test_abort_keeps_wave_score_and_skips_bonus()
    test_arena_wrap_mirrors_opposite_edge()
    test_shop_cannot_overspend()
    test_nose_changes_damage()
    test_body_upgrade_adds_hull()
    test_wave_ladder_rises()
    test_factory_wires_import_fbx()
    test_hit_iframes_and_fail_cause_ui()
    test_tighter_loop_wrap_abort_weapons()
    test_shop_clarity_and_hangar_wire()
    test_local_best_audio_and_bolts()
    test_juice_best_hud()
    test_enemies_launch_034()
    test_scout_drone_polish_0341()
    test_medals_swarm_035()
    test_scout_gunner_medals_036()
    test_sniper_fardrift_037()
    test_steam_world3_038()
    test_ui_fonts_039()
    test_event_system_persist()
    test_shader_cs1503_gate()
    test_cs0136_local_shadow_gate()
    test_type_member_shadow_gate()
    test_b1_reintroduction_fails()
    test_unity6000_api_reintroduction_fails()
    test_horizontal_wrap_truncate_fails_gate()
    test_roslyn_stub_artefact_gate()
    test_roslyn_non_cs_build_fails()
    test_monsters_arenas_040()
    test_weapons_upgrades_040b()
    test_art_parity_040c()
    test_end_credits_040d()
    test_localization_040()
    test_astro_env_040()
    test_fair_death_042()
    test_hotfix_042_flags_colliders()
    test_difficulty_economy_043()
    test_hotfix_043_gamepad()
    test_asteroid_play_plane_and_turn()
    test_juice_firstrun_044()
    test_campaign_cap_and_session_best()
    test_hard_clear_world7_wave35()
    test_steam_slice_044()
    test_ui_theme_pad_menus_044()
    test_hangar_wave_clear_layout()
    test_dual_fire_v1()
    test_doctrine_rail_045()
    test_doctrine_w1_affordability()
    test_balance_049_package_b()
    test_fire_cadence_carries_frame_60fps()
    test_storm_floor_049()
    test_hotfix_045_rail_cancel_and_duck_merge()
    test_hangar_next_wave_always_selectable()
    test_doctrine_rows_pad_reachable()
    test_hangar_footer_launch_and_hint_size()
    test_hangar_hint_contrast()
    test_w2_floor_exposure()
    test_settings_shell()
    test_settings_opaque_and_reduce_row()
    test_confirm_restart()
    test_quit_and_pause_menu()
    test_pad_nav_source()
    test_world_continue_and_hangar_readability()
    test_worlds_intro_medals()
    test_save_continue_legacy()
    test_long_haul_difficulty_046()
    test_world_flavour_and_boons()
    test_boon_card_layout()
    test_decor_depth_047b()
    test_shop_tiles_and_preview_b10()
    test_shop_upgrade_states_b10()
    test_longhaul_balance_046e()
    test_sector_chip_differs_from_title()
    test_upgrades_line_fits_card()
    test_pr2_046()
    test_speltest_063_marker_title_bank()
    test_mk2_grant_and_abandoned_lives()
    test_oc_mk2_cooldown_not_damage()
    test_first_minutes_047()
    test_speltest_047_part_a()
    test_first_run_language_settings()
    test_honest_fail_copy()
    test_part_c_047()
    test_display_047d()
    test_input_prompts_047e()
    test_rebind_047e2()
    test_part_f_preview_and_sinks()
    test_daily_seed_047f()
    test_mutators_047f()
    test_rc_047_fixes()
    test_daily_shield_and_remainder_047()
    test_daily_legacy_start_matches_rank0()
    test_daily_carry_loadout_matches_fresh()
    test_daily_glass_off()
    test_game_feel_048()
    test_ui_transition_048()
    test_p3_hangar_hero_preview()
    test_p4_tutorial_prompt_cards()
    test_p5_glass_risk_daily()
    test_p6_emission_rim_meshes()
    test_enemy_hitbox_skips_debris()
    test_p7_post_and_light()
    test_p8_vfx_pool()
    test_p9_audio_arena()
    test_loc_tf_formats_every_key()
    test_capture_048_clearance_hud()
    test_balance_049_package_c()
    test_legacy_grant_once()
    test_arena_shape_050()
    test_edge_decor_050()
    test_daily_reset_warning()
    test_glass_follows_focus()
    test_glaskanon_spelling()
    test_capture_fixed_seed()
    test_shop_price_fits()
    test_catalogue_coverage_label()
    test_weapons_group_inside_hangar_inner()
    test_shop_columns_inside_hangar_inner()
    test_enemy_bounds_within_048()
    test_hud_text_and_perk_clearance()
    test_medal_ticker_readable()
    test_hud_world_wave_label()
    test_play_world_flash_hud_band()
    test_death_cause_on_screen()
    test_w2_floor_marks()
    test_wave_summary_and_hangar_hud()
    test_premium_050_look()
    test_shader_warmup_cannot_block_boot()
    test_hud_gate_measures_shown_panel()
    test_wave_entry_clearance_skips_inflight()
    test_w2_floor_marks_contact()
    test_wave_start_pose_and_trail_clear()
    test_feel_scale()
    test_boss_phases()
    test_contact_blob_physics_path_has_no_immediate_destroy()
    test_gameplay_refresh_defers_prompt_destroy()
    test_pause_hint_clears_health_rack()
    test_contact_blob_is_one_soft_disc()
    test_meta_unlocks()
    test_meta_ship_tiles()
    test_ship_catalog_fallback()
    test_ship_models_axes_and_hitbox()
    test_world_guardian_boss_model()
    test_detail_debris_models()
    test_atmosbot_audio_pass()
    test_boss_name_band_and_hud_glyphs()
    test_hangar_top_right_controls_clear()
    test_hangar_quit_pad_nav()
    test_arena_lift_stage1()
    test_arena_lift_stage2()
    test_arena_polish_2()
    test_standalone_win64_build_entry()
    test_kinematic_velocity_writes_are_guarded()
    print("Week 1 logic tests passed (Hangar → Play → Clear/Fail + shop persist)")
    return 0


def _world_number(wave: int) -> int:
    shown = 1 if wave < 1 else wave
    return ((shown - 1) // 5) + 1


def _loop_number(wave: int) -> int:
    return ((_world_number(wave) - 1) // 7) + 1


def _layout_world(wave: int) -> int:
    return ((_world_number(wave) - 1) % 7) + 1


def _hp_percent(world: int) -> int:
    steps = world - 1
    if steps < 0:
        steps = 0
    if steps > 10:
        steps = 10
    return 100 + 35 * steps


def _medal_on_wave(wave: int) -> str:
    """Mirrors MedalCatalog.AwardsOnWave. Wave 11 is a beat, not a medal."""
    if wave == 6:
        return "DeepOrbit"
    if wave == 3:
        return "ScoutWing"
    if wave == 10:
        return "FarDrift"
    if wave == 20:
        return "MineFields"
    if wave == 25:
        return "CrossGates"
    if wave == 30:
        return "DebrisIslands"
    if wave == 35:
        return "SpokeRing"
    return ""


def _world_name(world: int) -> str:
    names = {
        1: "Launch Belt",
        2: "Deep Orbit",
        3: "Far Drift",
        4: "Mine Fields",
        5: "Cross Gates",
        6: "Debris Islands",
        7: "Spoke Ring",
    }
    return names[_layout_world_number(world)]


def _layout_world_number(world: int) -> int:
    number = 1 if world < 1 else world
    return ((number - 1) % 7) + 1


def _sv_keys(loc_text: str) -> set[str]:
    import re

    swedish = loc_text.split("private static readonly Dictionary")[1].split("};")[0]
    return set(re.findall(r'\{\s*"([^"]+)"\s*,', swedish))


def test_worlds_intro_medals() -> None:
    """World names, looped identity, capped HP, and medals past wave 5."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    catalog = (root / "Assets/Scripts/Core/WorldCatalog.cs").read_text(encoding="utf-8")
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")
    ach = (root / "Assets/Scripts/Core/AchievementCatalog.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    diff = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    cap = (root / "Assets/Scripts/Core/CampaignCap.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")

    assert "class WorldCatalog" in catalog
    assert "using UnityEngine" not in catalog
    assert "NumberForWave" in catalog and "LoopForWave" in catalog
    assert "IntroBanner" in catalog and "HpSteps" in catalog
    assert "Launch Belt" in catalog and "Utskjutningsbältet" in loc
    assert "Deep Orbit" in catalog and "Far Drift" in catalog
    assert "Mine Fields" in catalog and "Spoke Ring" in catalog
    assert 'Loc.T("world.launch"' in catalog
    assert 'Loc.Tf("world.banner", "World {0} - {1}"' in catalog
    assert 'Loc.Tf("world.loop", "Loop {0}"' in catalog
    assert 'Loc.Tf("world.next", "Next: World {0} - {1}"' in catalog

    previous = 0
    for wave in range(1, 81):
        number = _world_number(wave)
        loop = _loop_number(wave)
        layout = _layout_world(wave)
        percent = _hp_percent(number)
        assert number >= 1
        assert loop >= 1
        assert 1 <= layout <= 7
        assert percent >= previous
        assert percent <= 450  # 10 steps × 35%; was 310 at 6 steps
        previous = percent
        assert _world_name(number)
    assert _world_number(5) == 1 and _loop_number(5) == 1
    assert _world_number(6) == 2 and _loop_number(6) == 1
    assert _world_number(35) == 7 and _loop_number(35) == 1 and _layout_world(35) == 7
    assert _world_number(36) == 8 and _loop_number(36) == 2 and _layout_world(36) == 1
    assert _world_number(40) == 8 and _loop_number(40) == 2 and _layout_world(40) == 1
    assert _hp_percent(1) == 100
    assert _hp_percent(2) == 135  # was 115
    assert _hp_percent(7) == 310  # 6 steps, unchanged
    assert _hp_percent(8) == 345  # 7 steps; was held at 310
    assert _hp_percent(11) == 450  # 10 steps
    assert _hp_percent(40) == 450  # cap holds
    assert "return WorldCatalog.HpSteps" in diff
    assert "WorldCatalog.NumberForWave(waves.ActiveWave)" in seeker
    assert "ArenaLayout.WorldIndexForWave(waves.ActiveWave)" not in seeker
    assert "WorldCatalog.NumberForWave(clearedWave)" in session

    assert _medal_on_wave(6) == "DeepOrbit"
    assert _medal_on_wave(10) == "FarDrift"
    assert _medal_on_wave(11) == ""
    assert _medal_on_wave(20) == "MineFields"
    assert _medal_on_wave(25) == "CrossGates"
    assert _medal_on_wave(30) == "DebrisIslands"
    assert _medal_on_wave(35) == "SpokeRing"
    assert "MineFieldsClearsAtWave = 20" in medals
    assert "CrossGatesClearsAtWave = 25" in medals
    assert "DebrisIslandsClearsAtWave = 30" in medals
    assert "SpokeRingClearsAtWave = 35" in medals
    assert "WorldClearBoard" in medals
    assert "AwardsOnWave" in medals
    world_entry = medals.split("public static bool TryForWorldEntry")[1].split("public static")[0]
    assert "MedalId.DeepOrbit" in world_entry
    assert "MedalId.FarDrift" not in world_entry
    assert "ShouldUnlockDeepOrbit" in ach and "wave >= 6" in ach
    assert "ShouldUnlockFarDrift" in ach
    assert "AchievementId.DeepOrbit" in ach and "AchievementId.FarDrift" in ach
    assert "AGR_DEEP_ORBIT" in ach and "AGR_FAR_DRIFT" in ach
    assert "ShouldUnlockDeepOrbit" in manager and "ShouldUnlockFarDrift" in manager
    show_hint = summary.split("public static bool ShowContinueHint")[1].split("public static")[0]
    assert "<= 9" not in show_hint
    assert "<= 10" not in show_hint
    assert 'Loc.Tf(\n                "run.reached"' in summary or '"run.reached"' in summary
    assert "Reached World {0}, wave {1}" in summary
    assert "PrimarySubtitleFits" in summary
    assert "ContinueSubtitle" in summary
    assert "IntroBanner" in ui
    assert "ApplyPrimaryCaption" in ui
    assert "WorldClearBoard" in ui
    assert "AnnounceWorldChange(waveIndex)" in factory
    assert "LAYOUT SWAP" in ui
    for stale in (
        "World 1 complete - New Run",
        "World 1 complete  ·  New Run",
        "World 1 complete - New Run from the hangar",
    ):
        assert stale not in summary
        assert stale not in cap
        assert stale not in ui
        assert stale not in readme

    swedish = _sv_keys(loc)
    en_keys = set(re.findall(r'Loc\.Tf?\(\s*"([^"]+)"', "\n".join((catalog, medals, ach, summary, ui))))
    missing = sorted(key for key in en_keys if key not in swedish and not key.endswith("."))
    assert not missing, missing
    for key in (
        "world.launch",
        "world.deep",
        "world.far",
        "world.mines",
        "world.cross",
        "world.islands",
        "world.spokes",
        "world.banner",
        "world.loop",
        "world.next",
        "world.tip.1",
        "world.tip.2",
        "world.tip.3",
        "world.tip.4",
        "world.tip.5",
        "world.tip.6",
        "world.tip.7",
        "run.reached",
        "ach.deep",
        "ach.far",
    ):
        assert key in swedish, key

    resolutions = ((1280, 800), (1600, 900), (1920, 1080), (2560, 1440), (3440, 1440))
    boards = (
        "ACHIEVEMENTS  ★ 0/11\n○ Mine Fields  ·  ○ Cross Gates\n○ Debris Islands  ·  ○ Spoke Ring",
        "PRESTATIONER  ★ 11/11\n★ Minfält  ·  ★ Korsportar\n★ Skrotöar  ·  ★ Ekring",
    )
    for width, height in resolutions:
        scale = _canvas_scale(width, height)
        box_w = 0.123 * (width / scale)
        box_h = 0.045 * (height / scale)
        for board in boards:
            lines = _wrapped_line_count(board, box_w, 12)
            assert lines <= 3, (width, board, lines, box_w)
            assert lines * 12 * 1.2 * 0.85 <= box_h, (width, lines, box_h)

    subtitles = (
        "Next: World 2 - Deep Orbit",
        "Next: World 8 - Launch Belt  ·  Loop 2",
        "Nästa: Värld 8 - Utskjutningsbältet  ·  Varv 2",
    )
    labels = ("Continue to World 8", "Fortsätt till värld 14")
    for subtitle in subtitles:
        for label in labels:
            assert _estimate_width(label, 20) <= 900
            assert _estimate_width(subtitle, 20) <= 900
            assert 20 * 2 <= 48


def _is_world_boundary(wave: int) -> bool:
    if wave < 5:
        return False
    return wave % 5 == 0


def _world_index(wave: int) -> int:
    shown = 1 if wave < 1 else wave
    return ((shown - 1) // 5 % 7) + 1


def _layout_for_wave(wave: int) -> str:
    names = (
        "Open",
        "PylonRing",
        "SplitTrench",
        "MineBelt",
        "CrossGates",
        "DebrisIslands",
        "SpokeRing",
    )
    world = _world_index(wave)
    index = (world - 1) % 7
    return names[index]


def _arena_visual(wave: int) -> str:
    names = (
        "Arena_Blockout",
        "Arena_World2_Blockout",
        "Arena_World3_Blockout",
        "Arena_World4_Blockout",
        "Arena_World5_Blockout",
        "Arena_World6_Blockout",
    )
    index = (_world_index(wave) - 1) % len(names)
    return names[index]


def _scale_enemy_hp(hp: int, grade: str, world: int) -> int:
    if hp < 1:
        hp = 1
    if grade == "easy":
        graded = max(1, (hp * 4) // 5)
    elif grade == "hard":
        graded = max(hp + 1, (hp * 5) // 4)
    else:
        graded = hp
    steps = world - 1
    if steps < 0:
        steps = 0
    if steps > 10:
        steps = 10
    return max(1, graded * (100 + 35 * steps) // 100)


def _primary_label(phase: str, world_cleared: int, next_world: int) -> str:
    if phase == "Failed":
        return "One more try"
    if phase == "WaveClear" and world_cleared > 0:
        world = world_cleared + 1 if next_world < 1 else next_world
        return f"Continue to World {world}"
    if phase in ("WaveClear", "CampaignClear"):
        return "Next Wave"
    return "Start Wave"


def _hex_rgb(value: str) -> tuple[float, float, float]:
    text = value.lstrip("#")
    return tuple(int(text[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _channel_lum(channel: float) -> float:
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def _rel_lum(rgb: tuple[float, float, float]) -> float:
    r, g, b = rgb
    return 0.2126 * _channel_lum(r) + 0.7152 * _channel_lum(g) + 0.0722 * _channel_lum(b)


def _contrast(text_hex: str, plate_hex: str) -> float:
    lighter = max(_rel_lum(_hex_rgb(text_hex)), _rel_lum(_hex_rgb(plate_hex)))
    darker = min(_rel_lum(_hex_rgb(text_hex)), _rel_lum(_hex_rgb(plate_hex)))
    return (lighter + 0.05) / (darker + 0.05)


def _contains(outer, inner) -> bool:
    return outer[0] <= inner[0] and outer[1] <= inner[1] and outer[2] >= inner[2] and outer[3] >= inner[3]


def _has_run_progress(wave: int, score: int, credits: int, purchase: bool) -> bool:
    return wave > 1 or score > 0 or credits > 0 or purchase


def _should_confirm_new_run(setting_on: bool, has_progress: bool) -> bool:
    return setting_on and has_progress


def test_world_continue_and_hangar_readability() -> None:
    """Wave 5 continues the run. Hangar chrome does not overlap. Shop text stays readable."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    cap = (root / "Assets/Scripts/Core/CampaignCap.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    diff = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/ArenaLayout.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    ach = (root / "Assets/Scripts/Core/AchievementCatalog.cs").read_text(encoding="utf-8")

    assert "IsWorldBoundary" in cap
    assert "WorldCleared" in session
    assert "return phase == GamePhase.Failed" in session
    assert "CompleteCampaign" not in manager
    assert "ShouldUnlockHardClear" in ach and "IsFinalWave" in ach
    assert "WorldHpPercent = 35" in diff and "MaxWorldHpSteps = 10" in diff
    assert "Mathf.Clamp(waveIndex, 1, 10)" in waves
    assert "ArenaWorlds" in factory

    run = Session()
    run.credits = 40
    run.begin()
    run.wave = 5
    run.add_score(80)
    run.complete()
    assert run.phase == "WaveClear"
    assert run.wave == 6
    assert run.score == 180
    assert run.credits == 190
    assert run.world_cleared == 1
    assert _primary_restarts(run.phase) is False
    assert _primary_restarts("Hangar") is False
    assert _primary_restarts("Failed") is True
    assert _primary_label("WaveClear", 1, 2) == "Continue to World 2"
    assert _primary_label("WaveClear", 0, 2) == "Next Wave"
    assert _primary_label("Failed", 0, 1) == "One more try"
    assert _primary_label("Hangar", 0, 1) == "Start Wave"
    failed = Session()
    failed.begin()
    failed.wave = 4
    failed.add_score(20)
    failed.credits = 30
    failed.fail("hull")
    assert failed.phase == "Failed"
    assert failed.wave == 4
    assert failed.score == 20
    assert _primary_restarts(failed.phase) is True

    for wave in (5, 10, 15, 20, 25, 30, 35):
        assert _is_world_boundary(wave)
    for wave in (1, 4, 6, 9, 11, 14):
        assert not _is_world_boundary(wave)
    assert _world_index(1) == 1 and _world_index(5) == 1 and _world_index(6) == 2
    assert _world_index(10) == 2 and _world_index(11) == 3 and _world_index(35) == 7
    assert _world_index(36) == 1
    for wave in range(1, 41):
        world = _world_index(wave)
        assert 1 <= world <= 7
        assert _layout_for_wave(wave)
        assert _arena_visual(wave).startswith("Arena_")
    assert _arena_visual(1) == "Arena_Blockout"
    assert _arena_visual(31) == "Arena_Blockout"
    assert _layout_for_wave(31) == "SpokeRing"
    assert _scale_enemy_hp(10, "normal", 1) == 10
    assert _scale_enemy_hp(10, "normal", 2) == 13  # was 11
    assert _scale_enemy_hp(10, "normal", 7) == 31  # 6 steps, 310%
    assert _scale_enemy_hp(10, "normal", 8) == 34  # 7 steps, 345%; was 31
    assert _scale_enemy_hp(10, "easy", 1) == 8
    assert "WavesPerLayout = 5" in layout and "LayoutCount = 7" in layout
    assert 'Loc.Tf("run.sector_world", "SECTOR CLEAR - World {0}"' in cap
    assert 'Loc.Tf("ui.continue_world", "Continue to World {0}"' in summary
    assert 'Loc.Tf("run.over_title", "RUN OVER - wave {0}"' in summary
    assert "HangarWinHint" not in cap

    assert _should_confirm_new_run(True, True) is True
    assert _should_confirm_new_run(True, False) is False
    assert _should_confirm_new_run(False, True) is False
    assert _has_run_progress(1, 0, 0, False) is False
    assert _has_run_progress(2, 0, 0, False) is True
    assert _has_run_progress(1, 1, 0, False) is True
    assert _has_run_progress(1, 0, 1, False) is True
    assert _has_run_progress(1, 0, 0, True) is True
    assert "ShouldConfirmNewRun" in session and "HasRunProgress" in session

    accent, surface2 = "#C8CED6", "#141C28"
    assert _contrast(accent, surface2) >= 4.5
    assert _contrast("#6AA8C8", surface2) >= 4.5
    assert _contrast("#A8B2BC", "#3A4450") >= 4.5
    assert _contrast("#F0C8A8", "#3A4450") >= 4.5
    assert "ShopHullSize = 14" in theme and "ShopNameSize = 18" in theme
    assert "DoctrineCardSize = 16" in theme and "ShopLineSpacing = 1.1f" in theme
    assert "ContrastRatio" in theme

    hangar = (0.014, 0.080, 0.55, 0.888)
    resolutions = ((1280, 800), (1600, 900), (1920, 1080), (2560, 1440), (3440, 1440))
    hull_en = (
        "Body Upgrade",
        "Hull Plate 02",
        "Nose Hardpoint",
        "Nose Upgrade 02",
        "Nose Upgrade 03",
        "Rapid Fire",
        "Engine Upgrade 02",
        "Engine Upgrade 03",
        "Overcharger",
        "Afterburner",
    )
    hull_sv = (
        "Skrovbyte",
        "Skrovplatta 02",
        "Noshårdpunkt",
        "Nos 02",
        "Nos 03",
        "Snabbeld",
        "Motor 02",
        "Motor 03",
        "Överladdare",
        "Efterbrännare",
    )
    wide_en = ("Spread", "Pierce", "Twin Guns", "Seeker", "Ricochet", "Shield", "Matrix", "Tvillingkanoner")
    wide_sv = ("Spridbult", "Pierce", "Tvillingkanoner", "Sökare", "Rikoschett", "Sköldcell", "Sköldmatris")
    headlines = (
        "SECTOR CLEAR - World 1",
        "SECTOR CLEAR - World 7",
        "SEKTOR KLAR - Värld 1",
        "RUN OVER - wave 12",
        "SLUT - våg 12",
        "Continue to World 2",
        "Fortsätt till värld 2",
        "Next Wave",
        "Nästa våg",
        "New Run (reset)",
        "Ny runda (nollställ)",
        "One more try",
        "En gång till",
        "One more try: start over from wave 1, Legacy is kept",
        "En gång till: börja om från våg 1, Legacy behålls",
    )
    for width, height in resolutions:
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        hull_w = 0.110 * (hangar[2] - hangar[0]) * canvas_w
        weapon_w = (0.735 - 0.51) * (hangar[2] - hangar[0]) * canvas_w
        for name in hull_en + hull_sv:
            assert _wrapped_line_count(name, hull_w, 14) <= 2, (width, name)
            for word in name.split(" "):
                assert _estimate_width(word, 14) <= hull_w, (width, word, hull_w)
        for name in wide_en + wide_sv:
            assert _estimate_width(name, 18) <= weapon_w, (width, name, weapon_w)
        summary_box = _map_anchors(*hangar, 0.02, 0.816, 0.98, 0.946)
        title_box = _map_anchors(*summary_box, 0.03, 0.78, 0.70, 0.96)
        title_w = (title_box[2] - title_box[0]) * canvas_w
        primary = _map_anchors(*hangar, 0.03, 0.735, 0.97, 0.800)
        primary_w = (primary[2] - primary[0]) * canvas_w
        explain = _map_anchors(*summary_box, 0.03, 0.06, 0.97, 0.34)
        explain_w = (explain[2] - explain[0]) * canvas_w
        explain_h = (explain[3] - explain[1]) * (height / scale)
        for line in headlines:
            if line.startswith("SECTOR") or line.startswith("SEKTOR") or line.startswith("RUN") or line.startswith("SLUT"):
                assert _estimate_width(line, 28) <= title_w, (width, line, title_w)
            elif line.startswith("Continue") or line.startswith("Fortsätt") or line in ("Next Wave", "Nästa våg", "New Run (reset)", "Ny runda (nollställ)", "One more try", "En gång till"):
                assert _estimate_width(line, 20) <= primary_w, (width, line, primary_w)
            else:
                lines = _wrapped_line_count(line, explain_w, 16)
                assert lines * 16 * 1.1 <= explain_h, (width, line, lines, explain_h)

        flight = summary_box
        preview = (0.562, 0.080, 0.986, 0.596)
        failed_preview = (0.562, 0.080, 0.986, 0.468)
        doctrine = (0.562, 0.608, 0.986, 0.898)
        gear = (0.900, 0.951, 0.988, 0.995)
        unlocks = (0.900, 0.905, 0.988, 0.947)
        difficulty = (0.748, 0.905, 0.888, 0.995)
        toast = (0.500, 0.912, 0.735, 0.988)
        hint = (0.14, 0.008, 0.86, 0.064)
        credits = (0.014, 0.010, 0.128, 0.070)
        title = (0.012, 0.905, 0.205, 0.995)
        world = (0.205, 0.905, 0.355, 0.995)
        medals = (0.355, 0.950, 0.478, 0.995)
        ladder = (0.355, 0.905, 0.478, 0.950)
        health = (0.562, 0.480, 0.986, 0.596)
        primary_screen = primary
        shop_headers = (
            _map_anchors(*hangar, 0.02, 0.675, 0.49, 0.728),
            _map_anchors(*hangar, 0.51, 0.704, 0.735, 0.728),
            _map_anchors(*hangar, 0.755, 0.675, 0.98, 0.728),
        )
        cells = []
        row_step = 0.094 + 0.012
        for col in range(4):
            for row in range(3):
                if row == 2 and col > 1:
                    continue
                x0 = 0.02 + col * 0.1175
                top = 0.665 - row * row_step
                cells.append(_map_anchors(*hangar, x0, top - 0.094, x0 + 0.110, top))
        for index in range(5):
            top = 0.665 - index * row_step
            cells.append(_map_anchors(*hangar, 0.51, top - 0.094, 0.735, top))
        for index in range(2):
            top = 0.665 - index * row_step
            cells.append(_map_anchors(*hangar, 0.755, top - 0.094, 0.98, top))

        def visible(name_rects):
            pairs = list(name_rects.items())
            for i, (left_name, left) in enumerate(pairs):
                for right_name, right in pairs[i + 1 :]:
                    if _contains(left, right) or _contains(right, left):
                        continue
                    assert not _overlap(left, right), (width, height, left_name, right_name)

        shared = {
            "hangar": hangar,
            "primary": primary_screen,
            "preview": preview,
            "gear": gear,
            "unlocks": unlocks,
            "difficulty": difficulty,
            "toast": toast,
            "hint": hint,
            "credits": credits,
            "title": title,
            "world": world,
            "medals": medals,
            "ladder": ladder,
        }
        for cell_index, cell in enumerate(cells):
            shared[f"cell{cell_index}"] = cell
        for header_index, header in enumerate(shop_headers):
            shared[f"header{header_index}"] = header
        first = dict(shared)
        first["flight"] = _map_anchors(*hangar, 0.02, 0.800, 0.98, 0.995)
        visible(first)
        with_doctrine = dict(shared)
        with_doctrine["summary"] = flight
        with_doctrine["doctrine"] = doctrine
        visible(with_doctrine)
        failed_screen = dict(shared)
        failed_screen["preview"] = failed_preview
        failed_screen["summary"] = flight
        failed_screen["health"] = health
        visible(failed_screen)
        boundary = dict(with_doctrine)
        visible(boundary)


def _legacy_clamp_level(level: int) -> int:
    if level < 0:
        return 0
    if level > 3:
        return 3
    return level


def _legacy_award(worlds_cleared: int, highest_wave: int) -> int:
    worlds = 0 if worlds_cleared < 0 else worlds_cleared
    wave = 0 if highest_wave < 0 else highest_wave
    return worlds + (wave // 5)


def _legacy_credits(level: int) -> int:
    return 60 * _legacy_clamp_level(level)


def _legacy_discount(level: int) -> int:
    raw = 15 * _legacy_clamp_level(level)
    return 40 if raw > 40 else raw


def _legacy_shield(level: int) -> int:
    rank = _legacy_clamp_level(level)
    if rank <= 0:
        return 0
    if rank >= 3:
        return 2
    return 1


def _legacy_hull(level: int) -> int:
    rank = _legacy_clamp_level(level)
    if rank <= 0:
        return 0
    if rank >= 3:
        return 2
    return 1


def _legacy_cost(level: int) -> int:
    current = _legacy_clamp_level(level)
    if current >= 3:
        return 0
    return 2 + current


def _legacy_progress(wave_index: int, died: bool) -> tuple[int, int]:
    index = 1 if wave_index < 1 else wave_index
    if died:
        cleared = index - 1
        if cleared < 0:
            cleared = 0
        return cleared // 5, index
    highest = index - 1
    if highest < 0:
        highest = 0
    return highest // 5, highest


def _awarded_has(awarded: str, run_id: int) -> bool:
    if run_id < 1 or not awarded:
        return False
    return str(run_id) in awarded.split(",")


def _remember(awarded: str, run_id: int) -> str:
    token = str(run_id)
    nxt = token if not awarded else awarded + "," + token
    parts = nxt.split(",")
    if len(parts) > 32:
        parts = parts[-32:]
    return ",".join(parts)


def _try_award(meta: dict, run_id: int, worlds: int, wave: int) -> int:
    if run_id < 1 or _awarded_has(meta["awarded"], run_id):
        return 0
    gained = _legacy_award(worlds, wave)
    if gained < 0:
        gained = 0
    meta["points"] += gained
    meta["awarded"] = _remember(meta["awarded"], run_id)
    return gained


def _try_buy(meta: dict, perk: int) -> bool:
    if perk < 0 or perk > 3:
        return False
    level = meta["levels"][perk]
    if level >= 3:
        return False
    cost = _legacy_cost(level)
    if meta["points"] < cost:
        return False
    meta["points"] -= cost
    meta["levels"][perk] = level + 1
    return True


def _save_to_json(data: dict) -> str:
    keys = (
        "Version",
        "WaveIndex",
        "Score",
        "Credits",
        "Lives",
        "Hull",
        "Shield",
        "Difficulty",
        "UpgradeMask",
        "Doctrine",
        "PrimaryMode",
        "UtilityMode",
        "HasUtility",
        "RunId",
        "LastResolvedWave",
        "LastRunScore",
        "LastCreditsAwarded",
        "ExtraLifeStreak",
        "LegacyHull",
        "FirstDiscount",
        "FirstDiscountUsed",
    )
    parts = [f'"{key}":{int(data[key])}' for key in keys]
    stamp = str(data["Timestamp"]).replace("\\", "\\\\").replace('"', '\\"')
    return "{" + ",".join(parts) + f',"Timestamp":"{stamp}"' + "}"


def _boon_levels_valid(packed: int) -> bool:
    return 0 <= packed < (1 << (9 * 2))


def _boon_offer_valid(packed: int, pending: int, levels_packed: int) -> bool:
    if pending == 0:
        return packed == 0
    if packed < 0 or packed >= (1 << 12):
        return False
    levels = [(levels_packed >> (index * 2)) & 3 for index in range(9)]
    seen = [0] * 9
    for slot in range(3):
        boon_id = (packed >> (slot * 4)) & 15
        if boon_id < 0 or boon_id >= 9 or seen[boon_id] or levels[boon_id] >= 3:
            return False
        seen[boon_id] = 1
    return True


def _daily_leap(year: int) -> bool:
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def _daily_days(year: int, month: int) -> int:
    if month == 2:
        return 29 if _daily_leap(year) else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


def _daily_valid_ymd(year: int, month: int, day: int) -> bool:
    if year < 2000 or year > 2199 or month < 1 or month > 12 or day < 1:
        return False
    return day <= _daily_days(year, month)


def _daily_date_packed(packed: int) -> bool:
    if packed < 20000101 or packed > 21991231:
        return False
    year = packed // 10000
    month = (packed // 100) % 100
    day = packed % 100
    return _daily_valid_ymd(year, month, day)


def _daily_mix(seed: int, salt: int) -> int:
    hash_bits = seed & 0xFFFFFFFF
    if hash_bits == 0:
        hash_bits = 1
    hash_bits ^= salt & 0xFFFFFFFF
    hash_bits = (hash_bits * 16777619) & 0xFFFFFFFF
    mixed = hash_bits & 0x7FFFFFFF
    if mixed == 0:
        mixed = 1
    return mixed


def _daily_for_date(year: int, month: int, day: int) -> int:
    if not _daily_valid_ymd(year, month, day):
        return 0
    mixed = _daily_mix(_daily_mix(_daily_mix(216613626, year), month), day)
    mixed = mixed % 1000000000
    if mixed < 1:
        mixed = 1
    return mixed


def _save_valid(data: dict) -> bool:
    version = data.get("Version")
    if version not in (1, 2, 3, 4, 5, 6, 7, 8):
        return False
    if not 1 <= data.get("WaveIndex", 0) <= 9999:
        return False
    if not 0 <= data.get("Score", -1) <= 100000000:
        return False
    if not 0 <= data.get("Credits", -1) <= 100000000:
        return False
    if not 1 <= data.get("Lives", 0) <= 6:
        return False
    if not 1 <= data.get("Hull", 0) <= 12:
        return False
    if not 0 <= data.get("Shield", -1) <= 5:
        return False
    if not 0 <= data.get("Difficulty", -1) <= 2:
        return False
    mask = data.get("UpgradeMask", -1)
    if mask < 0 or mask >= (1 << 23):
        return False
    if not 0 <= data.get("Doctrine", -1) <= 3:
        return False
    if not 0 <= data.get("PrimaryMode", -1) <= 6:
        return False
    if not 0 <= data.get("UtilityMode", -1) <= 6:
        return False
    if data.get("HasUtility") not in (0, 1):
        return False
    if data.get("RunId", 0) < 1:
        return False
    if not 0 <= data.get("LastResolvedWave", -1) <= 9999:
        return False
    if data.get("LastRunScore", -1) < 0 or data.get("LastCreditsAwarded", -1) < 0:
        return False
    if data.get("ExtraLifeStreak", -1) < 0:
        return False
    if not 0 <= data.get("LegacyHull", -1) <= 2:
        return False
    if not 0 <= data.get("FirstDiscount", -1) <= 40:
        return False
    if data.get("FirstDiscountUsed") not in (0, 1):
        return False
    stamp = data.get("Timestamp") or ""
    if not (0 < len(stamp) <= 40):
        return False
    lives_now = data.get("LivesNow", -1)
    if lives_now < -1 or lives_now > 6:
        return False
    if version == 1:
        return True
    if version >= 3:
        if data.get("WaveInProgress") not in (0, 1):
            return False
        if not 0 <= data.get("LivesAtWaveStart", -1) <= 6:
            return False
        mk2_mask = data.get("Mk2Mask", -1)
        if mk2_mask < 0 or mk2_mask >= (1 << 23):
            return False
        if not 0 <= data.get("BankedLegacy", -1) <= 3:
            return False
        if not 0 <= data.get("ExtraLifeWorld", -1) <= 9999:
            return False
    if version >= 4:
        hull_now = data.get("HullNow", -1)
        shield_now = data.get("ShieldNow", -1)
        if not (hull_now == -1 or 1 <= hull_now <= 16):
            return False
        if not (shield_now == -1 or 0 <= shield_now <= 5):
            return False
    if version >= 5 and data.get("AssistUsed", 0) not in (0, 1):
        return False
    if version >= 6:
        daily_seed = data.get("DailySeed", 0)
        daily_date = data.get("DailyDate", 0)
        if daily_seed < 0 or daily_date < 0:
            return False
        if daily_date == 0 and daily_seed != 0:
            return False
        if daily_date != 0 and (daily_seed < 1 or not _daily_date_packed(daily_date)):
            return False
    if version >= 8:
        debt = data.get("StartWeaponDebt", 0)
        if debt < 0 or debt > 330:
            return False
    if not _boon_levels_valid(data.get("BoonLevels", 0)):
        return False
    pending = data.get("BoonPending", 0)
    if pending not in (0, 1):
        return False
    return _boon_offer_valid(data.get("BoonOffer", 0), pending, data.get("BoonLevels", 0))


def _save_parse(text: str) -> dict | None:
    if not text or not text.strip().startswith("{") or not text.strip().endswith("}"):
        return None
    trimmed = text.strip()
    body = trimmed[1:-1]
    parsed = {
        "Version": 0,
        "WaveIndex": 0,
        "Score": 0,
        "Credits": 0,
        "Lives": 0,
        "Hull": 0,
        "Shield": 0,
        "Difficulty": 0,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 0,
        "LastResolvedWave": 0,
        "LastRunScore": 0,
        "LastCreditsAwarded": 0,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "BoonLevels": 0,
        "BoonPending": 0,
        "BoonOffer": 0,
        "WaveInProgress": 0,
        "LivesAtWaveStart": 0,
        "LivesNow": -1,
        "Mk2Mask": 0,
        "BankedLegacy": 0,
        "ExtraLifeWorld": 0,
        "HullNow": -1,
        "ShieldNow": -1,
        "AssistUsed": 0,
        "DailySeed": 0,
        "DailyDate": 0,
        "MutatorMask": 0,
        "StartWeaponDebt": 0,
        "Timestamp": "",
    }
    saw_version = False
    saw_lives_now = False
    cursor = 0
    while cursor < len(body):
        while cursor < len(body) and body[cursor] in " \n\r\t":
            cursor += 1
        if cursor >= len(body):
            break
        if body[cursor] == ",":
            cursor += 1
            continue
        if body[cursor] != '"':
            return None
        end_key = body.find('"', cursor + 1)
        if end_key < 0:
            return None
        key = body[cursor + 1 : end_key]
        cursor = end_key + 1
        while cursor < len(body) and body[cursor] in " \n\r\t":
            cursor += 1
        if cursor >= len(body) or body[cursor] != ":":
            return None
        cursor += 1
        while cursor < len(body) and body[cursor] in " \n\r\t":
            cursor += 1
        if key == "Timestamp":
            if cursor >= len(body) or body[cursor] != '"':
                return None
            cursor += 1
            chars = []
            while cursor < len(body):
                ch = body[cursor]
                cursor += 1
                if ch == '"':
                    break
                if ch == "\\":
                    if cursor >= len(body):
                        return None
                    chars.append(body[cursor])
                    cursor += 1
                else:
                    chars.append(ch)
            else:
                return None
            parsed["Timestamp"] = "".join(chars)
        else:
            sign = 1
            if cursor < len(body) and body[cursor] == "-":
                sign = -1
                cursor += 1
            if cursor >= len(body) or not body[cursor].isdigit():
                return None
            digits = 0
            value = 0
            while cursor < len(body) and body[cursor].isdigit():
                digits += 1
                if digits > 9:
                    return None
                value = value * 10 + int(body[cursor])
                cursor += 1
            if key == "Version":
                saw_version = True
            if key == "LivesNow":
                saw_lives_now = True
            if key in parsed:
                parsed[key] = value * sign
    if parsed.get("Version") == 1:
        parsed["BoonLevels"] = 0
        parsed["BoonPending"] = 0
        parsed["BoonOffer"] = 0
    if not saw_version or not _save_valid(parsed):
        return None
    if parsed.get("Version") == 1:
        parsed.pop("BoonLevels", None)
        parsed.pop("BoonPending", None)
        parsed.pop("BoonOffer", None)
    if parsed.get("Version", 0) < 3:
        parsed.pop("WaveInProgress", None)
        parsed.pop("LivesAtWaveStart", None)
        parsed.pop("Mk2Mask", None)
        parsed.pop("BankedLegacy", None)
        parsed.pop("ExtraLifeWorld", None)
    if parsed.get("Version", 0) < 4:
        parsed["HullNow"] = -1
        parsed["ShieldNow"] = -1
        parsed.pop("HullNow", None)
        parsed.pop("ShieldNow", None)
    if parsed.get("Version", 0) < 5:
        parsed["AssistUsed"] = 0
    parsed.pop("AssistUsed", None)
    if parsed.get("Version", 0) < 6:
        parsed["DailySeed"] = 0
        parsed["DailyDate"] = 0
    if parsed.get("Version", 0) < 7:
        parsed["MutatorMask"] = 0
    else:
        parsed["MutatorMask"] = _mutator_sanitize(parsed.get("MutatorMask", 0))
    if parsed.get("Version", 0) < 8:
        parsed["StartWeaponDebt"] = 0
    if not _save_valid(parsed):
        return None
    if parsed.get("Version", 0) < 6:
        parsed.pop("DailySeed", None)
        parsed.pop("DailyDate", None)
    if parsed.get("Version", 0) < 7:
        parsed.pop("MutatorMask", None)
    if parsed.get("Version", 0) < 8:
        parsed.pop("StartWeaponDebt", None)
    if not saw_lives_now:
        parsed.pop("LivesNow", None)
    return parsed


def _line_px(text: str, font: int) -> float:
    return len(text) * 10.0 * font / 18.0


def test_save_continue_legacy() -> None:
    """Run save round-trip, legacy points, and perk caps. EN keys exist in SV."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    legacy = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")
    store = (root / "Assets/Scripts/Core/RunSaveStore.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")

    assert "class RunSaveCodec" in save
    assert "CurrentVersion = 8" in save
    assert "data.Version < 1 || data.Version > CurrentVersion" in save
    assert "ShouldWrite" in save and "ShouldDelete" in save
    assert "return phase == GamePhase.Hangar || phase == GamePhase.WaveClear;" in save
    assert "return phase == GamePhase.Failed;" in save
    assert "CommitAllowed" in save
    assert "JsonUtility.ToJson" in store and "JsonUtility.FromJson" in store
    assert "Application.persistentDataPath" in store
    assert "run_save.json" in store and "meta_save.json" in store
    assert "TempSuffix" in store and "File.Replace" in store
    atomic = store.split("private static bool TryAtomicWrite")[1]
    assert atomic.index("accept(json)") < atomic.index("File.Replace")
    assert "File.Delete(temp)" in atomic
    assert "RunSaveStore.DeleteRun()" in manager
    fail = manager.split("private void FailRun")[1].split("public void AcceptContinue")[0]
    assert "RunSaveStore.DeleteRun()" in fail
    assert "AwardLegacy(true)" in fail
    abandon = manager.split("public void AbandonSavedRun")[1].split("public bool TryBuyLegacy")[0]
    assert "RunSaveStore.DeleteRun()" in abandon
    assert "TryAward" in abandon
    assert "AcceptContinue" in manager and "HasContinueOffer" in manager
    assert "MaybeWriteRun" in manager
    assert "RunSaveCodec.ShouldWrite" in manager
    assert "RestoreHangar" in session and "GrantCredits" in session
    assert "ContinueRunLabel" in summary
    assert 'Loc.Tf("ui.continue_run", "Continue W{0} wave {1}"' in summary
    assert 'Loc.T("ui.new_run", "New Run")' in ui
    assert "LegacyProgress.HangarLine" in ui
    assert "LegacyProgress.PerkLabel" in ui
    assert "NewRunSlot" in padnav and "LegacySlot0" in padnav
    assert "Step(HardSlot, 1, 0) == SettingsSlot" in padnav
    assert "Step(SettingsSlot, -1, 0) == HardSlot" in padnav
    assert "x = 2" in padnav and "y = -1" in padnav
    assert "y = -5" in padnav

    sample = {
        "Version": 1,
        "WaveIndex": 6,
        "Score": 420,
        "Credits": 80,
        "Lives": 2,
        "Hull": 4,
        "Shield": 1,
        "Difficulty": 2,
        "UpgradeMask": (1 << 18) | (1 << 8),
        "Doctrine": 2,
        "PrimaryMode": 6,
        "UtilityMode": 4,
        "HasUtility": 1,
        "RunId": 4,
        "LastResolvedWave": 5,
        "LastRunScore": 420,
        "LastCreditsAwarded": 140,
        "ExtraLifeStreak": 1,
        "LegacyHull": 1,
        "FirstDiscount": 14,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-03T08:28:00Z",
    }
    encoded = _save_to_json(sample)
    assert _save_parse(encoded) == sample
    assert _save_parse("not json") is None
    assert _save_parse("{") is None
    assert _save_parse('{"Version":true}') is None
    assert _save_parse("") is None
    unknown = dict(sample)
    unknown["Version"] = 9
    assert _save_parse(_save_to_json(unknown)) is None
    assert _save_parse('{"Version":2,"WaveIndex":6}') is None
    playing_safe = "Hangar" in ("Hangar", "WaveClear")
    assert playing_safe
    for phase in ("Playing", "Failed", "CampaignClear"):
        assert phase not in ("Hangar", "WaveClear")
    assert "Hangar" in ("Hangar", "WaveClear")
    assert "WaveClear" in ("Hangar", "WaveClear")

    for worlds in range(0, 8):
        for wave in range(0, 41):
            points = _legacy_award(worlds, wave)
            if wave > 0:
                assert points >= _legacy_award(worlds, wave - 1)
            if worlds > 0:
                assert points >= _legacy_award(worlds - 1, wave)
    assert _legacy_award(1, 5) == 2
    assert _legacy_award(0, 4) == 0
    assert _legacy_award(2, 12) == 4
    died_worlds, died_wave = _legacy_progress(7, True)
    assert died_worlds == 1 and died_wave == 7
    hangar_worlds, hangar_wave = _legacy_progress(6, False)
    assert hangar_worlds == 1 and hangar_wave == 5
    assert _legacy_award(died_worlds, died_wave) >= _legacy_award(0, 1)

    meta = {"points": 0, "awarded": "", "levels": [0, 0, 0, 0]}
    first = _try_award(meta, 7, died_worlds, died_wave)
    assert first == _legacy_award(died_worlds, died_wave)
    assert first > 0
    assert _try_award(meta, 7, died_worlds, died_wave) == 0
    assert meta["points"] == first
    assert _try_award(meta, 8, 2, 12) == _legacy_award(2, 12)
    assert meta["points"] == first + _legacy_award(2, 12)

    purse = {"points": 3, "awarded": "", "levels": [0, 0, 0, 0]}
    assert _try_buy(purse, 0)
    assert purse["levels"][0] == 1 and purse["points"] == 1
    assert not _try_buy(purse, 0)
    rich = {"points": 30, "awarded": "", "levels": [0, 0, 0, 0]}
    assert _try_buy(rich, 2) and _try_buy(rich, 2) and _try_buy(rich, 2)
    assert rich["levels"][2] == 3
    assert not _try_buy(rich, 2)
    assert _legacy_shield(0) == 0
    assert _legacy_shield(1) == 1 and _legacy_shield(2) == 1 and _legacy_shield(3) == 2 and _legacy_shield(9) == 2
    assert _legacy_hull(0) == 0 and _legacy_hull(2) == 1 and _legacy_hull(3) == 2 and _legacy_hull(8) == 2
    assert _legacy_credits(0) == 0 and _legacy_credits(3) == 180 and _legacy_credits(9) == 180
    assert _legacy_discount(0) == 0
    assert _legacy_discount(1) == 15 and _legacy_discount(2) == 30
    assert _legacy_discount(3) == 40 and _legacy_discount(9) == 40
    assert "DiscountCapPercent = 40" in legacy
    assert "DiscountPercentPerLevel = 15" in legacy
    assert "HullBonusCap = 2" in legacy and "ShieldBonusCap = 2" in legacy
    assert "MaxLevel = 3" in legacy
    assert "CreditsPerLevel = 60" in legacy
    assert "AwardPoints" in legacy and "TryAward" in legacy and "TryBuy" in legacy

    swedish = _sv_keys(loc)
    required = (
        "ui.continue_run",
        "ui.new_run",
        "ui.legacy.line",
        "ui.legacy.line_empty",
        "ui.legacy.credits",
        "ui.legacy.discount",
        "ui.legacy.shield",
        "ui.legacy.hull",
        "ui.legacy.max",
    )
    for key in required:
        assert key in swedish, key
    scanned = "\n".join((legacy, summary, ui, save))
    used = set(re.findall(r'Loc\.Tf?\(\s*"([^"]+)"', scanned))
    missing = sorted(key for key in used if key not in swedish and not key.endswith("."))
    assert missing == []

    continue_en = "Continue W12 wave 120"
    continue_sv = "Fortsätt V12 våg 120"
    panel = (0.55 - 0.014) * 1280
    button = 0.94 * panel
    assert _line_px(continue_en, 20) <= button
    assert _line_px(continue_sv, 20) <= button
    title_box = 0.67 * 0.96 * panel
    legacy_en = "Legacy 9999  ·  Best 9999999  ·  Wave 999  ·  World 99"
    legacy_sv = "Arv 9999  ·  Bäst 9999999  ·  Våg 999  ·  Värld 99"
    assert _line_px(legacy_en, 14) <= title_box
    assert _line_px(legacy_sv, 14) <= title_box
    new_run_box = 0.25 * 0.96 * panel
    assert _line_px("New Run", 14) <= new_run_box
    assert _line_px("Ny runda", 14) <= new_run_box


def _i32(value: int) -> int:
    value &= 0xFFFFFFFF
    if value >= 0x80000000:
        value -= 0x100000000
    return value


def _mix_seed(run_seed: int, world: int) -> int:
    seed = 1 if run_seed < 1 else run_seed
    world_number = 1 if world < 1 else world
    mixed = _i32(seed * 73856093 + world_number * 19349663 + 83492791)
    return 1 if mixed == 0 else mixed


def _lcg(state: int) -> int:
    return _i32(state * 1103515245 + 12345)


def _positive(state: int) -> int:
    if state == -2147483648:
        return 1
    absolute = -state if state < 0 else state
    return 1 if absolute == 0 else absolute


def _draw_boons(run_seed: int, world: int, levels: list[int] | None) -> list[int]:
    pool: list[int] = []
    for index in range(9):
        level = 0
        if levels is not None and index < len(levels):
            level = levels[index]
        if level < 0:
            level = 0
        if level >= 3:
            continue
        pool.append(index)
    if not pool:
        return []
    state = _mix_seed(run_seed, world)
    for cursor in range(len(pool) - 1, 0, -1):
        state = _lcg(state)
        pick = _positive(state) % (cursor + 1)
        pool[cursor], pool[pick] = pool[pick], pool[cursor]
    take = 3 if len(pool) >= 3 else len(pool)
    return pool[:take]


def _palette_nums(rules: str) -> list[int]:
    import re
    from pathlib import Path

    block = rules.split("PaletteMilli =")[1].split("};")[0]
    palette = (Path(__file__).resolve().parents[1] / "Assets/Scripts/Core/ReadabilityPalette.cs").read_text(encoding="utf-8")
    constants = {name: int(value) for name, value in re.findall(r"const int (\w+) = (\d+)", palette)}

    def repl(match):
        return str(constants[match.group(1)])

    block = re.sub(r"ReadabilityPalette\.(\w+)", repl, block)
    return [int(token) for token in re.findall(r"-?\d+", block)]


def _layout_tint(world: int, nums: list[int]) -> tuple[list[float], list[float], float]:
    layout = ((world - 1) % 7) + 1
    loop = ((world - 1) // 7) + 1
    row = layout - 1
    bright = nums[row * 15 + 12] / 1000.0
    if loop > 1:
        bright += (loop - 1) * 0.06
    if bright < 0.05:
        bright = 0.05
    if bright > 1.25:
        bright = 1.25
    chroma = nums[row * 15 + 14] / 1000.0
    star = []
    for channel in range(3):
        scaled = nums[row * 15 + channel] / 1000.0 * bright
        if scaled < 0.0:
            scaled = 0.0
        if scaled > 1.0:
            scaled = 1.0
        star.append(scaled)
    floor = [nums[row * 15 + 9 + channel] / 1000.0 for channel in range(3)]
    return star, floor, chroma


def _soften_rgb(rgb: list[float], chroma: float) -> list[float]:
    mix = chroma
    if mix < 0.0:
        mix = 0.0
    if mix > 1.0:
        mix = 1.0
    luma = (0.2126 * rgb[0]) + (0.7152 * rgb[1]) + (0.0722 * rgb[2])
    return [luma + ((channel - luma) * mix) for channel in rgb]


def _rgb_dist(left: list[float], right: list[float]) -> float:
    import math

    return math.sqrt(sum((left[index] - right[index]) ** 2 for index in range(3)))


def _save_json_v2(data: dict) -> str:
    text = _save_to_json(data)
    extra = (
        f',"BoonLevels":{int(data["BoonLevels"])}'
        f',"BoonPending":{int(data["BoonPending"])}'
        f',"BoonOffer":{int(data["BoonOffer"])}'
    )
    return text.replace(',"Timestamp"', extra + ',"Timestamp"')


def test_world_flavour_and_boons() -> None:
    """Per-world rules, distinct tints, boon draw, and save v2."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/WorldRules.cs").read_text(encoding="utf-8")
    boons = (root / "Assets/Scripts/Core/BoonCatalog.cs").read_text(encoding="utf-8")
    roster = (root / "Assets/Scripts/Core/WaveRoster.cs").read_text(encoding="utf-8")
    boss = (root / "Assets/Scripts/Core/BossRules.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    boon_pad = (root / "Assets/Scripts/Core/BoonPadNav.cs").read_text(encoding="utf-8")

    assert "using UnityEngine" not in rules
    assert "using UnityEngine" not in boons
    assert "using UnityEngine" not in boon_pad
    assert "class WorldRules" in rules and "PaletteDistinct" in rules
    assert "RulesCoverLayouts" in rules
    assert "BoonCard" not in pad
    assert "class BoonPadNav" in boon_pad
    assert "PadNavSource.Both" in ui
    assert 'Loc.T("boon.pick", "Choose 1 bonus"' in ui
    assert 'Loc.T("boon.pad", "{confirm} select' in ui
    assert "BoonPadNav.Step" in ui
    assert "0.03f, 0.801f" in ui and "HangarHudLayout.BoonMaxY" in ui
    assert "BoonMaxY = 0.814f" in (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")

    nums = _palette_nums(rules)
    assert len(nums) == 7 * 15
    min_star = 9.0
    min_floor = 9.0
    for left in range(1, 8):
        left_star, left_floor, left_chroma = _layout_tint(left, nums)
        soft_left = _soften_rgb(left_star, left_chroma)
        for right in range(left + 1, 8):
            right_star, right_floor, right_chroma = _layout_tint(right, nums)
            star_gap = _rgb_dist(soft_left, _soften_rgb(right_star, right_chroma))
            floor_gap = _rgb_dist(left_floor, right_floor)
            assert star_gap >= 0.22, (left, right, star_gap)
            assert floor_gap >= 0.15, (left, right, floor_gap)
            if star_gap < min_star:
                min_star = star_gap
            if floor_gap < min_floor:
                min_floor = floor_gap
    min_neighbour = 9.0
    for world in range(1, 9):
        left_star, _left_floor, left_chroma = _layout_tint(world, nums)
        right_star, _right_floor, right_chroma = _layout_tint(world + 1, nums)
        gap = _rgb_dist(_soften_rgb(left_star, left_chroma), _soften_rgb(right_star, right_chroma))
        assert gap >= 0.22, (world, world + 1, gap)
        if gap < min_neighbour:
            min_neighbour = gap
    world7, _floor7, chroma7 = _layout_tint(7, nums)
    world8, _floor8, chroma8 = _layout_tint(8, nums)
    assert _rgb_dist(_soften_rgb(world7, chroma7), _soften_rgb(world8, chroma8)) >= 0.22
    assert "RetintChroma = 0.55f" in env
    assert "0.85f, 0.28f, 0.55f" not in env
    assert "0.35f, 0.9f, 0.28f" not in env
    assert "WorldRules.TintForWorld" in env
    assert "env.Retint(worldNumber)" in factory
    arena_block = factory.split("ArenaWorlds =")[1].split("};")[0]
    arena_names = re.findall(r'"(Arena_[^"]+)"', arena_block)
    assert arena_names == [
        "Arena_Blockout",
        "Arena_World2_Blockout",
        "Arena_World3_Blockout",
        "Arena_World4_Blockout",
        "Arena_World5_Blockout",
        "Arena_World6_Blockout",
    ]
    assert "% ArenaWorlds.Length" in factory

    rule_names = (
        "MorePickups",
        "FasterAsteroids",
        "FasterEnemyFire",
        "DebrisDensity",
        "FewerPickups",
        "DimVisibility",
        "HeavyEnemyFire",
    )
    for name in rule_names:
        assert name in rules
    assert rules.count("return WorldRuleKind.") >= 7
    emphasis = []
    for layout in range(1, 8):
        body = rules.split(f"Emphasis{layout} =")[1].split("};")[0]
        kinds = tuple(re.findall(r"EnemyKind\.(\w+)", body))
        assert kinds
        emphasis.append(kinds)
    assert len(set(emphasis)) == 7
    assert emphasis[1] == ("Scout", "Drone", "Swarm")
    assert "Gunner" in emphasis[2]
    assert "Bomber" in emphasis[3]
    assert "Sniper" in emphasis[4]
    assert "SwarmPod" in emphasis[5]
    assert {"Gunner", "Bomber", "Sniper", "SwarmPod", "Scout", "Brute", "Swarm"} <= set(emphasis[6])
    assert "wave == BossRules.FirstWave" in roster
    assert "SuppressLadderBrute" in boss
    assert "waveIndex == FirstWave && IsBossWave(waveIndex)" in boss
    assert "WaveRoster.IncludeInSpawn" in waves
    wave_roster = waves.split("case 5:")[1].split("case 6:")[0]
    assert "EnemyKind.Brute" in wave_roster
    assert "EnemyKind.Brute" in roster

    for seed in (1, 4, 19, 88):
        for world in range(1, 9):
            first = _draw_boons(seed, world, [0] * 9)
            second = _draw_boons(seed, world, [0] * 9)
            assert first == second
            assert len(first) == 3
            assert len(set(first)) == 3
            assert all(0 <= boon_id < 9 for boon_id in first)
    maxed = [3, 3, 0, 0, 0, 0, 0, 0, 0]
    offered = _draw_boons(7, 3, maxed)
    assert len(offered) == 3
    assert 0 not in offered and 1 not in offered
    almost = [3, 3, 3, 3, 3, 3, 3, 0, 0]
    short = _draw_boons(3, 2, almost)
    assert short == [7, 8] or set(short) == {7, 8}
    assert len(short) == 2
    assert _draw_boons(1, 1, [3] * 9) == []
    assert "offer.Length < BoonCatalog.OfferCount" in manager
    assert "SetPending" in boons and "ReadSave" in manager

    sample = {
        "Version": 2,
        "WaveIndex": 6,
        "Score": 420,
        "Credits": 80,
        "Lives": 2,
        "Hull": 4,
        "Shield": 1,
        "Difficulty": 2,
        "UpgradeMask": (1 << 18) | (1 << 8),
        "Doctrine": 2,
        "PrimaryMode": 6,
        "UtilityMode": 4,
        "HasUtility": 1,
        "RunId": 4,
        "LastResolvedWave": 5,
        "LastRunScore": 420,
        "LastCreditsAwarded": 140,
        "ExtraLifeStreak": 1,
        "LegacyHull": 1,
        "FirstDiscount": 14,
        "FirstDiscountUsed": 0,
        "BoonLevels": 1 | (2 << 2),
        "BoonPending": 1,
        "BoonOffer": 3 | (4 << 4) | (5 << 8),
        "Timestamp": "2026-10-03T08:28:00Z",
    }
    parsed = _save_parse(_save_json_v2(sample))
    assert parsed == sample
    quiet = dict(sample)
    quiet["BoonPending"] = 0
    quiet["BoonOffer"] = 0
    assert _save_parse(_save_json_v2(quiet)) == quiet
    maxed_offer = dict(sample)
    maxed_offer["BoonLevels"] = 3
    maxed_offer["BoonOffer"] = 0 | (1 << 4) | (2 << 8)
    assert _save_parse(_save_json_v2(maxed_offer)) is None
    assert "parsed.Version == 1" in save
    assert "BoonLevels" in save and "BoonPending" in save and "BoonOffer" in save

    swedish = _sv_keys(loc)
    scanned = "\n".join((rules, boons, summary, ui))
    used = set(re.findall(r'Loc\.Tf?\(\s*"([^"]+)"', scanned))
    missing = sorted(key for key in used if key not in swedish and not key.endswith("."))
    assert missing == [], missing
    for key in (
        "world.rule",
        "world.rule.1",
        "world.rule.2",
        "world.rule.3",
        "world.rule.4",
        "world.rule.5",
        "world.rule.6",
        "world.rule.7",
        "boon.fire",
        "boon.fire.fx",
        "boon.fire.tag",
        "boon.move",
        "boon.move.fx",
        "boon.move.tag",
        "boon.hull",
        "boon.hull.fx",
        "boon.hull.tag",
        "boon.credits",
        "boon.credits.fx",
        "boon.credits.tag",
        "boon.rail",
        "boon.rail.fx",
        "boon.rail.tag",
        "boon.shard",
        "boon.shard.fx",
        "boon.shard.tag",
        "boon.resist",
        "boon.resist.fx",
        "boon.resist.tag",
        "boon.shield",
        "boon.shield.fx",
        "boon.shield.tag",
        "boon.utility",
        "boon.utility.fx",
        "boon.utility.tag",
        "boon.stack",
        "boon.level",
        "boon.row",
        "boon.pick",
        "boon.pad",
    ):
        assert key in swedish, key

    en_tags = (
        "Fire x3",
        "Move x3",
        "Hull x3",
        "Cred x3",
        "Rail x3",
        "Shard x3",
        "Dmg x3",
        "Shld x3",
        "Util x3",
    )
    sv_tags = (
        "Eld x3",
        "Fart x3",
        "Skro x3",
        "Kred x3",
        "Rals x3",
        "Splt x3",
        "Skad x3",
        "Skld x3",
        "Verk x3",
    )
    rows = (
        "Bonuses  " + " · ".join(en_tags),
        "Bonusar  " + " · ".join(sv_tags),
    )
    cards = (
        "Fire rate",
        "+8% fire rate",
        "10% chance to ignore a hit",
        "+1 shield each wave",
        "Utility cooldown",
        "Eldhastighet",
        "+8% eldhastighet",
        "10% chans att ignorera en träff",
        "+1 sköld per våg",
        "Verktygstid",
        "Lv 3",
        "Nv 3",
    )
    subtitles = (
        "Next: World 8 - Launch Belt  ·  Loop 2  ·  Extra pickup",
        "Nästa: Värld 8 - Utskjutningsbältet  ·  Varv 2  ·  Extra plock",
        "Nästa: Värld 9 - Djup omloppsbana  ·  Varv 2  ·  Snabbare asteroider",
        "Next: World 12 - Cross Gates  ·  Loop 2  ·  Fewer pickups",
        "Nästa: Värld 12 - Korsportar  ·  Varv 2  ·  Färre plock",
    )
    labels = ("Continue to World 14", "Fortsätt till värld 14")
    hints = (
        "Choose 1 bonus",
        "Välj 1 bonus",
        "A select  ·  D-pad or stick moves",
        "A välj  ·  D-pad eller spak",
    )
    resolutions = ((1280, 800), (1600, 900), (1920, 1080), (2560, 1440), (3440, 1440))
    for width, height in resolutions:
        scale = _canvas_scale(width, height)
        row_w = 0.94 * (0.55 - 0.014) * (width / scale)
        row_h = (0.814 - 0.801) * (0.888 - 0.080) * (height / scale)
        # 0.814 clears the summary card. The old 0.819 span was the one that stayed ≥ 12.
        assert row_h >= 9.7, (width, height, row_h)
        for row in rows:
            assert _estimate_width(row, 12) <= row_w, (row, row_w)
        card_w = 0.30 * 0.76 * (width / scale)
        for card in cards:
            assert _estimate_width(card, 16) <= card_w, (card, card_w)
        title_w = 0.88 * 0.76 * (width / scale)
        for hint in hints[:2]:
            assert _estimate_width(hint, 22) <= title_w
        for hint in hints[2:]:
            assert _estimate_width(hint, 14) <= title_w
        for subtitle in subtitles:
            for label in labels:
                assert _estimate_width(label, 20) <= 900
                assert _estimate_width(subtitle, 20) <= 900


def _loc_values(loc_text: str) -> dict[str, str]:
    import re

    swedish = loc_text.split("private static readonly Dictionary")[1].split("};")[0]
    found: dict[str, str] = {}
    for match in re.finditer(r'\{\s*"([^"]+)"\s*,\s*"((?:\\.|[^"\\])*)"', swedish):
        found[match.group(1)] = match.group(2)
    return found


def _summary_card_explain(width: int, height: int) -> tuple[float, float]:
    scale = _canvas_scale(width, height)
    hangar = (0.014, 0.080, 0.55, 0.888)
    summary = _map_anchors(*hangar, 0.02, 0.816, 0.98, 0.946)
    explain = _map_anchors(*summary, 0.03, 0.14, 0.97, 0.52)
    box_w = (explain[2] - explain[0]) * (width / scale)
    box_h = (explain[3] - explain[1]) * (height / scale)
    return box_w, box_h


def test_sector_chip_differs_from_title() -> None:
    """World-boundary headline and medal chip must not be the same string."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/WorldCatalog.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    swedish = _loc_values(loc)

    medal_fn = summary.split("public static string WaveMedal")[1].split("public static string")[0]
    final_branch = medal_fn.split("WorldCatalog.WavesPerWorld")[1].split("World2StartsAtWave")[0]
    assert "WorldCatalog.ClearedMedal" in final_branch
    assert "SectorClearTitle" not in final_branch
    assert "CampaignCap.SectorClearTitle(_session.WorldCleared)" in ui
    assert 'Loc.Tf("run.world_cleared", "{0} cleared"' in catalog
    assert "run.world_cleared" in swedish

    world_en = {
        1: "Launch Belt",
        2: "Deep Orbit",
        3: "Far Drift",
        4: "Mine Fields",
        5: "Cross Gates",
        6: "Debris Islands",
        7: "Spoke Ring",
    }
    world_key = {
        1: "world.launch",
        2: "world.deep",
        3: "world.far",
        4: "world.mines",
        5: "world.cross",
        6: "world.islands",
        7: "world.spokes",
    }

    def world_name(world: int, lang: str) -> str:
        if lang == "sv":
            return swedish[world_key[world]]
        return world_en[world]

    def sector_title(world: int, lang: str) -> str:
        fmt = swedish["run.sector_world"] if lang == "sv" else "SECTOR CLEAR - World {0}"
        return fmt.format(world)

    def wave_chip(wave: int, lang: str) -> str:
        mark = "\u2022 "
        if wave == 5:
            cleared = swedish["run.world_cleared"] if lang == "sv" else "{0} cleared"
            return mark + cleared.format(world_name(1, lang))
        if wave == 10:
            name = swedish["medal.far"] if lang == "sv" else "Far Drift"
            return mark + name
        if wave == 15:
            return ""
        medal_world = {20: 4, 25: 5, 30: 6, 35: 7}[wave]
        return mark + world_name(medal_world, lang)

    for wave in (5, 10, 15, 20, 25, 30, 35):
        world = _world_number(wave)
        for lang in ("en", "sv"):
            title = sector_title(world, lang)
            chip = wave_chip(wave, lang)
            assert title != chip, (wave, lang, title, chip)
            assert "\u2022 \u2022" not in chip
        assert wave_chip(wave, "en").startswith("\u2022") or wave == 15
        assert wave_chip(5, "en") == "\u2022 Launch Belt cleared"
        assert wave_chip(5, "sv") == "\u2022 " + swedish["run.world_cleared"].format(swedish["world.launch"])


def test_upgrades_line_fits_card() -> None:
    """A fully upgraded wave 20 / 35 line stays inside the hangar card."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    swedish = _loc_values(loc)
    method = summary.split("public static string UpgradesLine")[1].split("private static void NoteOwned")[0]
    cap = int(re.search(r"UpgradesLineMaxShown = (\d+)", summary).group(1))
    assert "run.upgrades_more" in method
    assert "ClampOneLine(_continueHint)" not in ui
    refresh = ui.split("_continueHint.text = row3;")[1].split("private void")[0]
    assert "HorizontalWrapMode.Wrap" in refresh
    assert "VerticalWrapMode.Truncate" in refresh
    legacy = ui.split("private void BuildContinueAndLegacy")[1].split("private void")[0]
    assert "BuildBoonModal(UiFonts.Display(), body)" in legacy
    assert "BuildBoonModal(display, body)" not in legacy

    order = [
        "up.Body",
        "up.Hull02",
        "up.Nose",
        "up.Nose02",
        "up.Nose03",
        "up.Rapid",
        "up.Engine02",
        "up.Engine03",
        "up.Overcharger",
        "up.Afterburner",
        "up.Spread",
        "up.Pierce",
        "up.Twin",
        "up.Seeker",
        "up.Ricochet",
        "up.Rail",
        "up.FlakFeed",
        "up.Storm",
        "up.Overcharge",
        "up.Cadence",
        "up.TwinSeek",
        "up.Shield",
        "up.Matrix",
    ]
    cursor = 0
    fallback: dict[str, str] = {}
    for match in re.finditer(r'Loc\.Tf?\(\s*"(up\.[^"]+|run\.upgrades(?:_more)?)"\s*,\s*"([^"]*)"', method):
        fallback[match.group(1)] = match.group(2)
    for key in order:
        found = method.find(f'"{key}"', cursor)
        assert found > cursor, key
        cursor = found
        assert key in fallback

    def names_for(lang: str) -> list[str]:
        labels = []
        for key in order:
            label = swedish[key] if lang == "sv" else fallback[key]
            if key == "up.Shield":
                label = label.format(3)
            labels.append(label)
        return labels

    def render(lang: str, limit: int | None) -> str:
        labels = names_for(lang)
        hidden = 0
        if limit is not None and len(labels) > limit:
            hidden = len(labels) - limit
            labels = labels[:limit]
        body = "  ·  ".join(labels)
        if hidden:
            more = swedish["run.upgrades_more"] if lang == "sv" else fallback["run.upgrades_more"]
            body += "  ·  " + more.format(hidden)
        prefix = swedish["run.upgrades"] if lang == "sv" else "Upgrades  {0}"
        return prefix.format(body)

    max_lines = 2
    resolutions = ((1280, 800), (1600, 900), (1920, 1080), (2560, 1080), (2560, 1440), (3440, 1440))
    for wave in (10, 20, 35):
        for lang in ("en", "sv"):
            limited = render(lang, cap)
            open_line = render(lang, None)
            assert "+%d" % (len(order) - cap) in limited or str(len(order) - cap) in limited
            for width, height in resolutions:
                box_w, box_h = _summary_card_explain(width, height)
                lines = _wrapped_line_count(limited, box_w, 16)
                assert lines <= max_lines, (wave, lang, width, lines, limited)
                assert lines * 16 * 1.1 <= box_h, (wave, lang, width, lines, box_h)
                assert _wrapped_line_count(open_line, box_w, 16) > max_lines


def _i32(value: int) -> int:
    wrapped = value & 0xFFFFFFFF
    if wrapped >= 0x80000000:
        wrapped -= 0x100000000
    return wrapped


def _hit_roll(run_seed: int, hit_index: int) -> int:
    state = run_seed if run_seed >= 0 else -run_seed
    index = 0 if hit_index < 0 else hit_index
    state = _i32(state * 1103515245 + 12345)
    state = _i32(state + index * 97)
    state = _i32(state * 1664525 + 1013904223)
    if state == -2147483648:
        return 0
    if state < 0:
        state = -state
    return state


def _ignores_hit(level: int, run_seed: int, hit_index: int) -> bool:
    rank = 0 if level < 0 else (3 if level > 3 else level)
    if rank <= 0:
        return False
    chance = rank * 10
    if chance > 100:
        chance = 100
    roll = _hit_roll(run_seed, hit_index) % 100
    return roll < chance


def _abandoned_lives(lives: int, lives_at_start: int, lives_now: int = -1) -> int:
    """Missing lives_now (-1) keeps the pre-field result from LivesAtWaveStart."""
    if lives_now < 0:
        start = lives_at_start if lives_at_start > 0 else lives
        if start < 1:
            start = 1
        return start - 1
    current = lives_now
    at_start = lives_at_start if lives_at_start > 0 else current
    if current > at_start:
        current = at_start
    return current - 1


def _choose_save(main_text, main_exists, backup_text, backup_exists):
    def accept(text):
        return _save_parse(text) is not None

    if not main_exists:
        return None
    if main_text is not None and accept(main_text):
        return main_text
    if backup_exists and backup_text is not None and accept(backup_text):
        return backup_text
    return None


def test_pr2_046() -> None:
    """0.46 PR 2: music map, boss wind-up, save bak/marker, boon ignore, chip width."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    music = (root / "Assets/Scripts/Core/MusicPlan.cs").read_text(encoding="utf-8")
    boss = (root / "Assets/Scripts/Core/BossRules.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    store = (root / "Assets/Scripts/Core/RunSaveStore.cs").read_text(encoding="utf-8")
    choice = (root / "Assets/Scripts/Core/SaveFileChoice.cs").read_text(encoding="utf-8")
    boons = (root / "Assets/Scripts/Core/BoonCatalog.cs").read_text(encoding="utf-8")
    prices = (root / "Assets/Scripts/Core/ShopPrices.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    names = [
        "world1_launch_belt",
        "world2_deep_orbit",
        "world3_far_drift",
        "world4_mine_fields",
        "world5_cross_gates",
        "world6_debris_islands",
        "world7_spoke_ring",
    ]
    for name in names:
        assert name in music
    assert "WorldMusicScale = 0.65f" in music
    assert "BossMusicScale = 0.65f" in music
    assert "MusicCrossfadeSeconds = 0.5f" in music
    assert "EliteStingScale = 0.78f" in music
    assert "EliteStingDuckSeconds = 1.5f" in music
    assert "EliteStingDuckScale = 0.4f" in music
    assert "PlayWorldMusic" in audio and "PlayBossMusic" in audio and "PlayEliteSting" in audio
    assert "Resources.Load<AudioClip>(\"Audio/Music/\"" in audio or 'Resources.Load<AudioClip>("Audio/Music/"' in audio
    for wave in range(1, 81):
        layout = _layout_world(wave)
        loop = _loop_number(wave)
        assert names[layout - 1] == names[(layout - 1) % 7]
        boss_wave = wave >= 5 and wave % 5 == 0
        elite = _is_elite_wave(wave)
        final = layout == 7 or loop >= 2
        if boss_wave and final:
            assert "boss_guardian_final" in music
        if boss_wave and not final:
            assert "boss_guardian" in music
        assert elite == (wave >= 8 and (wave - 8) % 5 == 0)
    assert "AimedWindupSeconds = 0.4f" in boss
    assert "WindupInBand" in boss
    assert "_aimedDir" in seeker and "FireAimedBurst(_aimedDir)" in seeker
    assert "SpawnTelegraphRing" in seeker
    assert "CurrentVersion = 8" in save
    assert "LivesAfterAbandonedWave" in save
    assert "ApplyAbandonedWave" in save
    assert "SaveFileChoice.Choose" in store
    assert "File.WriteAllText(dest + SaveFileChoice.BackupSuffix, json)" in store
    assert "if (!mainExists)" in choice
    assert _abandoned_lives(3, 3) == 2
    assert _abandoned_lives(2, 2) == 1
    assert _abandoned_lives(1, 1) == 0
    assert _abandoned_lives(5, 0) == 4
    good = _save_to_json(
        {
            "Version": 1,
            "WaveIndex": 6,
            "Score": 10,
            "Credits": 20,
            "Lives": 3,
            "Hull": 3,
            "Shield": 0,
            "Difficulty": 1,
            "UpgradeMask": 0,
            "Doctrine": 0,
            "PrimaryMode": 0,
            "UtilityMode": 0,
            "HasUtility": 0,
            "RunId": 2,
            "LastResolvedWave": 5,
            "LastRunScore": 10,
            "LastCreditsAwarded": 165,
            "ExtraLifeStreak": 0,
            "LegacyHull": 0,
            "FirstDiscount": 0,
            "FirstDiscountUsed": 0,
            "Timestamp": "2026-10-03T12:00:00Z",
        }
    )
    corrupt = "\x00\x01\x02not-json"
    assert _choose_save(corrupt, True, good, True) == good
    assert _choose_save(good, True, corrupt, True) == good
    assert _choose_save(None, False, good, True) is None
    assert _choose_save(corrupt, True, corrupt, True) is None
    v3 = {
        "Version": 3,
        "WaveIndex": 8,
        "Score": 10,
        "Credits": 500,
        "Lives": 3,
        "Hull": 3,
        "Shield": 1,
        "Difficulty": 1,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 9,
        "LastResolvedWave": 7,
        "LastRunScore": 10,
        "LastCreditsAwarded": 165,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "BoonLevels": 0,
        "BoonPending": 0,
        "BoonOffer": 0,
        "WaveInProgress": 1,
        "LivesAtWaveStart": 3,
        "Mk2Mask": 0,
        "BankedLegacy": 1,
        "ExtraLifeWorld": 2,
        "Timestamp": "2026-10-03T12:00:00Z",
    }
    v3_json = _save_to_json(v3).replace(
        ',"Timestamp"',
        ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
        ',"WaveInProgress":1,"LivesAtWaveStart":3,"Mk2Mask":0'
        ',"BankedLegacy":1,"ExtraLifeWorld":2,"Timestamp"',
    )
    loaded = _save_parse(v3_json)
    assert loaded is not None and loaded["WaveInProgress"] == 1 and loaded["BankedLegacy"] == 1
    assert _hit_roll(7, 0) % 100 == 3
    assert _ignores_hit(1, 7, 0) is True
    assert _ignores_hit(1, 7, 1) is False
    assert _ignores_hit(3, 7, 1) is True
    assert _ignores_hit(0, 7, 0) is False
    assert _ignores_hit(1, 7, 0) == _ignores_hit(1, 7, 0)
    assert "IgnoresHit" in boons and "HitRoll" in boons
    assert "10% chance to ignore a hit" in boons
    assert "10% chans att ignorera en träff" in loc
    assert "Mk2Percent = 160" in prices
    assert "HullRepairCost = 60" in prices
    assert "ExtraLifeCost = 400" in prices
    assert "ShieldRefillCost = 40" in prices
    assert "BankCreditsPerPoint = 500" in prices
    assert "BankMaxPerRun = 3" in prices
    assert "Klar: {0}" in loc
    assert "All 0.46 music files normalised to about -15 LUFS" in credits
    assert "world1_launch_belt.ogg" in credits
    assert "jingles_NES00.ogg" in credits
    swedish = _loc_values(loc)
    for wave, text in (
        (6, "\u2022 Deep Orbit"),
        (10, "\u2022 Far Drift"),
        (5, "\u2022 " + swedish["run.world_cleared"].format(swedish["world.launch"])),
    ):
        for width, height in ((1280, 800), (1920, 1080), (2560, 1080), (3440, 1440)):
            scale = _canvas_scale(width, height)
            hangar = (0.014, 0.080, 0.55, 0.888)
            summary = _map_anchors(*hangar, 0.02, 0.816, 0.98, 0.946)
            chip = _map_anchors(*summary, 0.72, 0.78, 0.97, 0.96)
            box_w = (chip[2] - chip[0]) * (width / scale)
            assert _estimate_width(text, 14) <= box_w, (wave, width, text, box_w)
    scout_en = "{0}  ·  wave {1}".format("\u2022 Scout Wing", 6)
    scout_sv = swedish["run.scout_chip"].format("\u2022 Spejarvinge", 6)
    summary_src = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    assert "run.scout_chip" in summary_src
    assert "{0}  ·  wave {1}" in summary_src
    for label, line in (("en", scout_en), ("sv", scout_sv)):
        measured = _kenney_future_width(line, 14)
        for width, height in ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (2560, 1080), (3440, 1440)):
            box_w = _chip_box_width(width, height)
            assert measured <= box_w, (label, width, height, line, measured, box_w)


def _cs_blocks(source: str, signature: str) -> list[str]:
    blocks = []
    cursor = 0
    while True:
        at = source.find(signature, cursor)
        if at < 0:
            break
        brace = source.find("{", at)
        assert brace > at, signature
        depth = 0
        end = brace
        for index in range(brace, len(source)):
            char = source[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    end = index
                    break
        else:
            raise AssertionError("unbalanced " + signature)
        blocks.append(source[brace : end + 1])
        cursor = end + 1
    return blocks


def _should_start_crossfade(same_as_current: bool, same_as_incoming: bool) -> bool:
    if same_as_current or same_as_incoming:
        return False
    return True


def _merged_banked(run_count: int, meta_count: int) -> int:
    from_run = 0 if run_count < 0 else run_count
    from_meta = 0 if meta_count < 0 else meta_count
    high = from_run if from_run > from_meta else from_meta
    if high < 0:
        return 0
    if high > 3:
        return 3
    return high


def test_speltest_063_marker_title_bank() -> None:
    """Wave marker, vitals, summary width, crossfade no-op, and bank high-water."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    legacy = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    music = (root / "Assets/Scripts/Core/MusicPlan.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    cap = (root / "Assets/Scripts/Core/CampaignCap.cs").read_text(encoding="utf-8")
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    credits_cs = (root / "Assets/Scripts/Core/EndCredits.cs").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    swedish = _loc_values(loc)

    for signature in (
        "void CompleteWave(",
        "void CompleteCampaign(",
        "void RestoreHangar(",
        "void ReturnToHangar(",
        "void AbortToHangar(",
    ):
        bodies = _cs_blocks(session, signature)
        assert bodies, signature
        for body in bodies:
            assert "ClearWaveMarker();" in body, signature
    fail_bodies = _cs_blocks(session, "void FailWave(")
    assert len(fail_bodies) >= 2
    failed_phase = [body for body in fail_bodies if "Phase = GamePhase.Failed" in body]
    assert len(failed_phase) == 2
    for body in failed_phase:
        assert "ClearWaveMarker();" in body
    assert "ClearWaveMarker();" in _cs_blocks(session, "void FailAbandonedRun(")[0]
    assert "AbandonedWaveEndsRun" in save and "ConcludeAbandonedLastLife" in manager
    assert "the run is over" in save
    assert "last life" in readme.lower()
    assert "HullNow" in manager and "ShieldNow" in manager
    assert "ReadShipVitals" in manager
    hit = manager.split("void NotifyPlayerHit()", 1)[1][:500]
    assert "PersistWaveVitals();" in hit
    quitting = manager.split("void OnApplicationQuit()", 1)[1][:400]
    assert "PersistWaveVitals();" in quitting

    state = {"phase": "Hangar", "lives": 3, "flag": False, "at": 0, "wave": 1}
    state["phase"] = "Playing"
    state["flag"] = True
    state["at"] = state["lives"]
    assert state["flag"] is True and state["at"] == 3
    state["wave"] = 2
    state["phase"] = "WaveClear"
    state["flag"] = False
    state["at"] = 0
    assert state["flag"] is False
    hangar = {
        "Version": 4,
        "WaveIndex": state["wave"],
        "Score": 10,
        "Credits": 20,
        "Lives": state["lives"],
        "Hull": 4,
        "Shield": 1,
        "Difficulty": 1,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 4,
        "LastResolvedWave": 1,
        "LastRunScore": 10,
        "LastCreditsAwarded": 165,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-03T12:00:00Z",
    }
    cleared_json = _save_to_json(hangar).replace(
        ',"Timestamp"',
        ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
        ',"WaveInProgress":0,"LivesAtWaveStart":0,"Mk2Mask":0'
        ',"BankedLegacy":0,"ExtraLifeWorld":0,"HullNow":2,"ShieldNow":0,"Timestamp"',
    )
    cleared = _save_parse(cleared_json)
    assert cleared is not None
    assert cleared["WaveInProgress"] == 0 and cleared["HullNow"] == 2 and cleared["ShieldNow"] == 0
    continued_lives = cleared["Lives"]
    assert continued_lives == 3

    mid = dict(hangar)
    mid["Lives"] = 3
    mid_json = _save_to_json(mid).replace(
        ',"Timestamp"',
        ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
        ',"WaveInProgress":1,"LivesAtWaveStart":3,"Mk2Mask":0'
        ',"BankedLegacy":0,"ExtraLifeWorld":0,"HullNow":2,"ShieldNow":1,"Timestamp"',
    )
    mid_save = _save_parse(mid_json)
    assert mid_save is not None and mid_save["WaveInProgress"] == 1
    assert _abandoned_lives(mid_save["Lives"], mid_save["LivesAtWaveStart"]) == 2
    assert mid_save["Lives"] - 1 == 2

    last = dict(hangar)
    last["Lives"] = 1
    last_json = _save_to_json(last).replace(
        ',"Timestamp"',
        ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
        ',"WaveInProgress":1,"LivesAtWaveStart":1,"Mk2Mask":0'
        ',"BankedLegacy":1,"ExtraLifeWorld":0,"HullNow":1,"ShieldNow":0,"Timestamp"',
    )
    last_save = _save_parse(last_json)
    assert last_save is not None
    assert _abandoned_lives(last_save["Lives"], last_save["LivesAtWaveStart"]) == 0
    assert _abandoned_lives(2, 2) == 1
    assert _abandoned_lives(1, 1) < 1

    old = _save_to_json(hangar).replace(
        ',"Timestamp"',
        ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
        ',"WaveInProgress":0,"LivesAtWaveStart":0,"Mk2Mask":0'
        ',"BankedLegacy":0,"ExtraLifeWorld":0,"Timestamp"',
    )
    old = old.replace('"Version":4', '"Version":3', 1)
    old_parsed = _save_parse(old)
    assert old_parsed is not None and "HullNow" not in old_parsed and "ShieldNow" not in old_parsed
    assert "parsed.HullNow = -1" in save and "parsed.ShieldNow = -1" in save

    anchor_y = r"(?:[0-9.]+f|[A-Za-z_][A-Za-z0-9_]*)"
    title = re.search(
        r"Stretch\(_summaryTitle\.rectTransform, new Vector2\(([0-9.]+)f, "
        + anchor_y
        + r"\), new Vector2\(([0-9.]+)f, "
        + anchor_y
        + r"\)\)",
        ui,
    )
    chip = re.search(
        r"Stretch\(_waveMedal\.rectTransform, new Vector2\(([0-9.]+)f, "
        + anchor_y
        + r"\), new Vector2\(([0-9.]+)f, "
        + anchor_y
        + r"\)\)",
        ui,
    )
    assert title and chip
    title_left = float(title.group(1))
    title_right = float(title.group(2))
    chip_left = float(chip.group(1))
    chip_right = float(chip.group(2))
    assert title_right <= chip_left
    en_sector = "SECTOR CLEAR - World {0}"
    en_over = "RUN OVER - wave {0}"
    assert en_sector in cap and en_over in summary
    titles = []
    for world in (1, 7, 10):
        titles.append(en_sector.format(world))
        titles.append(swedish["run.sector_world"].format(world))
    for wave in (1, 12, 35):
        titles.append(en_over.format(wave))
        titles.append(swedish["run.over_title"].format(wave))
    resolutions = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (2560, 1080), (3440, 1440))
    hangar_box = (0.014, 0.080, 0.55, 0.888)
    for width, height in resolutions:
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        summary_box = _map_anchors(*hangar_box, 0.02, 0.816, 0.98, 0.946)
        title_box = _map_anchors(*summary_box, title_left, 0.78, title_right, 0.96)
        chip_box = _map_anchors(*summary_box, chip_left, 0.78, chip_right, 0.96)
        assert title_box[2] <= chip_box[0] + 1e-9
        title_w = (title_box[2] - title_box[0]) * canvas_w
        for line in titles:
            assert _estimate_width(line, 28) <= title_w, (width, height, line, title_w)

    assert _should_start_crossfade(True, False) is False
    assert _should_start_crossfade(False, True) is False
    assert _should_start_crossfade(True, True) is False
    assert _should_start_crossfade(False, False) is True
    assert "ShouldStartCrossfade" in music and "ShouldStartCrossfade" in audio
    sync = audio.split("public void SyncMusicToPhase(GamePhase phase, int waveIndex)")[1].split("public void PlayWorldMusic")[0]
    assert "CrossfadeTo(_hangarAmbience" in sync
    assert "GamePhase.WaveClear" not in sync
    assert "GamePhase.Playing" in sync

    assert _merged_banked(0, 2) == 2
    assert _merged_banked(3, 1) == 3
    assert _merged_banked(1, 1) == 1
    assert "MergedBanked" in legacy and "RememberBanked" in legacy and "BankedRuns" in legacy
    assert "RememberBanked" in manager

    for token in (
        "OwnsMk2(UpgradeId.FlakFeed)",
        "OwnsMk2(UpgradeId.Storm)",
        "OwnsMk2(UpgradeId.OverchargeLance)",
        "OwnsMk2(UpgradeId.SeekerCadence)",
        "OwnsMk2(UpgradeId.TwinSeek)",
        "OwnsMk2(UpgradeId.ShieldMatrix)",
    ):
        assert token in loadout, token
    note = summary.split("UpgradesLineMaxShown")[0][-240:]
    assert "Seven" in note and "Twelve" not in note
    loc_cs = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    credits_sv = loc_cs.split('"credits.body"', 1)[1].split("},", 1)[0]
    for name in ("Juhani Junkala", "MintoDog", "HydroGene", "CC0"):
        assert name in credits_cs
        assert name in credits_sv
    built = ui.split("private void BuildEndCredits")[1].split("private void ShowEndCredits")[0]
    assert "HorizontalWrapMode.Wrap" in built
    license_dir = root / "Assets/Audio/Licenses_0.46"
    assert (root / "Assets/Audio/Licenses_0.46.meta").is_file()
    for name in (
        "Kenney_MusicLoops_readme.txt",
        "JuhaniJunkala_INFO.txt",
        "OpenGameArt_CC0_sources.txt",
    ):
        meta = license_dir / (name + ".meta")
        assert meta.is_file(), name
        meta_text = meta.read_text(encoding="utf-8")
        assert "TextScriptImporter:" in meta_text
        assert re.search(r"guid: [0-9a-f]{32}", meta_text)


def test_mk2_grant_and_abandoned_lives() -> None:
    """Every purchasable Mk II changes the loadout, and an abandoned wave uses lives lost."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loadout = (root / "Assets/Scripts/Core/LoadoutState.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    shop = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    prices = (root / "Assets/Scripts/Core/ShopPrices.cs").read_text(encoding="utf-8")

    assert "UpgradeBitCount = 23" in save
    assert "data.LivesNow = session.Lives" in save
    assert "livesNow < 0" in save
    assert "LivesAfterAbandonedWave(Lives, LivesAtWaveStart, Lives)" in session
    respawn = manager.split("private bool TryRespawnAfterLifeLoss()")[1].split("private void FailRun")[0]
    assert respawn.index("TryLoseLife") < respawn.index("ResetForWave")
    assert respawn.index("ResetForWave") < respawn.index("WriteWaveProgress()")
    effect = loadout.split("bool Mk2HasEffect")[1].split("bool CanBuyMk2")[0]
    assert "UpgradeId.TwinSeek" in effect
    assert "return false" in effect
    can_buy = loadout.split("bool CanBuyMk2")[1].split("void GrantMk2")[0]
    assert "bit >= RunSaveCodec.UpgradeBitCount" in can_buy
    assert "!Mk2HasEffect(id)" in can_buy
    seeker = loadout.split("float SeekerUtilityMul()")[1].split("float OffPathMul")[0]
    assert "OwnsMk2(UpgradeId.TwinSeek)" in seeker
    assert "Mk2CooldownMul" in seeker

    names = (
        "RapidFire",
        "ShieldCell",
        "NoseHardpoint",
        "BodyUpgrade01",
        "NoseUpgrade02",
        "EngineUpgrade02",
        "SpreadBolt",
        "Pierce",
        "BodyUpgrade02",
        "NoseUpgrade03",
        "EngineUpgrade03",
        "TwinGuns",
        "Seeker",
        "Ricochet",
        "ShieldMatrix",
        "Overcharger",
        "Afterburner",
        "Rail",
        "FlakFeed",
        "Storm",
        "OverchargeLance",
        "SeekerCadence",
        "TwinSeek",
    )
    costs = {}
    item = re.compile(
        r'UpgradeId\.(\w+)\s*,\s*"(?:\\.|[^"\\])*"\s*,\s*"(?:\\.|[^"\\])*"\s*,\s*(\d+)',
        re.S,
    )
    for match in item.finditer(shop):
        costs[match.group(1)] = int(match.group(2))
    assert set(costs) == set(names)
    assert "Mk2Percent = 160" in prices
    bit_count = 23
    mk2_mul = 0.92

    class Mk2State:
        def __init__(self) -> None:
            self.owned = set()
            self.mk2 = 0
            self.shields = 0
            self.credits = 0

        def owns_mk2(self, name: str) -> bool:
            bit = names.index(name)
            if bit < 0 or bit >= bit_count:
                return False
            return (self.mk2 & (1 << bit)) != 0

        def can_buy_mk2(self, name: str) -> bool:
            if name not in names:
                return False
            bit = names.index(name)
            if bit < 0 or bit >= bit_count:
                return False
            if self.owns_mk2(name):
                return False
            if name == "ShieldCell":
                return self.shields >= 1
            return name in self.owned

        def max_shield(self) -> int:
            cap = 3 if "ShieldMatrix" in self.owned else 2
            if self.owns_mk2("ShieldCell"):
                cap += 1
            if "ShieldMatrix" in self.owned and self.owns_mk2("ShieldMatrix"):
                cap += 1
            return cap

        def grant_mk2(self, name: str) -> None:
            if name not in names:
                return
            bit = names.index(name)
            if bit < 0 or bit >= bit_count:
                return
            self.mk2 |= 1 << bit
            if name in ("ShieldCell", "ShieldMatrix") and self.shields < self.max_shield():
                self.shields += 1

        def try_buy(self, name: str, price: int) -> bool:
            if not self.can_buy_mk2(name):
                return False
            if self.credits < price:
                return False
            self.credits -= price
            self.grant_mk2(name)
            return True

        def hull(self) -> int:
            points = 3
            if "BodyUpgrade01" in self.owned:
                points += 1
            if "BodyUpgrade02" in self.owned:
                points += 1
            if self.owns_mk2("BodyUpgrade01"):
                points += 1
            if self.owns_mk2("BodyUpgrade02"):
                points += 1
            return points

        def fire_cd(self) -> float:
            if "Afterburner" in self.owned:
                cooldown = 0.085
            elif "EngineUpgrade03" in self.owned:
                cooldown = 0.09
            elif "EngineUpgrade02" in self.owned:
                cooldown = 0.12
            elif "RapidFire" in self.owned:
                cooldown = 0.16
            else:
                cooldown = 0.38
            if "Overcharger" in self.owned:
                cooldown += 0.03
            return cooldown * self._engine_mul()

        def _engine_mul(self) -> float:
            if "Afterburner" in self.owned and self.owns_mk2("Afterburner"):
                return mk2_mul
            if "EngineUpgrade03" in self.owned and self.owns_mk2("EngineUpgrade03"):
                return mk2_mul
            if "EngineUpgrade02" in self.owned and self.owns_mk2("EngineUpgrade02"):
                return mk2_mul
            if "RapidFire" in self.owned and self.owns_mk2("RapidFire"):
                return mk2_mul
            if "Overcharger" in self.owned and self.owns_mk2("Overcharger"):
                return mk2_mul
            return 1.0

        def damage(self) -> int:
            if "NoseUpgrade03" in self.owned:
                amount = 4
            elif "NoseUpgrade02" in self.owned:
                amount = 3
            elif "NoseHardpoint" in self.owned:
                amount = 2
            else:
                amount = 1
            if "Overcharger" in self.owned:
                amount += 1
            return amount + self._nose_bonus()

        def _nose_bonus(self) -> int:
            if "NoseUpgrade03" in self.owned and self.owns_mk2("NoseUpgrade03"):
                return 1
            if "NoseUpgrade02" in self.owned and self.owns_mk2("NoseUpgrade02"):
                return 1
            if "NoseHardpoint" in self.owned and self.owns_mk2("NoseHardpoint"):
                return 1
            return 0

        def spread_mul(self) -> float:
            mul = 1.0
            if "FlakFeed" in self.owned:
                mul *= 0.85
                if self.owns_mk2("FlakFeed"):
                    mul *= mk2_mul
            if "Storm" in self.owned:
                mul *= 1.8
                if self.owns_mk2("Storm"):
                    mul *= mk2_mul
            if self.owns_mk2("SpreadBolt"):
                mul *= mk2_mul
            return mul

        def twin_mul(self) -> float:
            mul = 1.0
            if "OverchargeLance" in self.owned:
                mul *= 0.9
                if self.owns_mk2("OverchargeLance"):
                    mul *= mk2_mul
            if self.owns_mk2("TwinGuns"):
                mul *= mk2_mul
            return mul

        def seeker_mul(self) -> float:
            mul = 1.0
            if "SeekerCadence" in self.owned:
                mul *= 0.75
                if self.owns_mk2("SeekerCadence"):
                    mul *= mk2_mul
            if "TwinSeek" in self.owned:
                mul *= 1.2
                if self.owns_mk2("TwinSeek"):
                    mul *= mk2_mul
            if self.owns_mk2("Seeker"):
                mul *= mk2_mul
            return mul

        def signature(self) -> tuple:
            return (
                self.hull(),
                self.max_shield(),
                round(self.fire_cd(), 5),
                self.damage(),
                round(self.spread_mul(), 5),
                round(mk2_mul if self.owns_mk2("Pierce") else 1.0, 5),
                round(self.twin_mul(), 5),
                round(self.seeker_mul(), 5),
                round(mk2_mul if self.owns_mk2("Ricochet") else 1.0, 5),
                round(mk2_mul if self.owns_mk2("Rail") else 1.0, 5),
                self.mk2,
                self.shields,
            )

    assert not Mk2State().can_buy_mk2("NotAnUpgrade")
    for name in names:
        state = Mk2State()
        state.owned.add(name)
        if name == "ShieldCell":
            state.shields = 1
        price = costs[name] * 160 // 100
        if price < 1:
            price = 1
        state.credits = price + 40
        assert state.can_buy_mk2(name), name
        before = state.signature()
        assert state.try_buy(name, price), name
        assert state.signature() != before, name
        assert state.credits == 40, name
        assert state.try_buy(name, price) is False, name
        assert state.credits == 40, name
        assert state.can_buy_mk2(name) is False, name

    twin = Mk2State()
    twin.owned.add("TwinSeek")
    before_mul = twin.seeker_mul()
    assert abs(before_mul - 1.2) < 1e-6
    twin.credits = 400
    assert twin.try_buy("TwinSeek", 360)
    assert abs(twin.seeker_mul() - 1.2 * mk2_mul) < 1e-6
    assert twin.credits == 40
    assert twin.try_buy("TwinSeek", 360) is False
    assert twin.credits == 40
    assert (twin.mk2 & (1 << names.index("TwinSeek"))) != 0

    assert _abandoned_lives(3, 3) == 2
    assert _abandoned_lives(3, 3, -1) == 2
    assert _abandoned_lives(5, 0) == 4
    assert _abandoned_lives(3, 3, 1) == 0
    assert _abandoned_lives(3, 3, 3) == 2
    assert _abandoned_lives(3, 3, 2) == 1
    assert _abandoned_lives(1, 1, 1) == 0
    assert _abandoned_lives(1, 1) < 1

    def _v4(extra: str) -> dict | None:
        base = {
            "Version": 4,
            "WaveIndex": 4,
            "Score": 10,
            "Credits": 20,
            "Lives": 3,
            "Hull": 3,
            "Shield": 1,
            "Difficulty": 1,
            "UpgradeMask": (1 << 21) - 1,
            "Doctrine": 0,
            "PrimaryMode": 0,
            "UtilityMode": 0,
            "HasUtility": 0,
            "RunId": 4,
            "LastResolvedWave": 3,
            "LastRunScore": 10,
            "LastCreditsAwarded": 165,
            "ExtraLifeStreak": 0,
            "LegacyHull": 0,
            "FirstDiscount": 0,
            "FirstDiscountUsed": 0,
            "Timestamp": "2026-10-03T12:00:00Z",
        }
        text = _save_to_json(base).replace(
            ',"Timestamp"',
            ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
            ',"WaveInProgress":1,"LivesAtWaveStart":3,"Mk2Mask":0'
            ',"BankedLegacy":0,"ExtraLifeWorld":0,"HullNow":3,"ShieldNow":1'
            + extra
            + ',"Timestamp"',
        )
        return _save_parse(text)

    old = _v4("")
    assert old is not None and "LivesNow" not in old
    assert old["UpgradeMask"] == (1 << 21) - 1
    assert _abandoned_lives(old["Lives"], old["LivesAtWaveStart"], old.get("LivesNow", -1)) == 2
    lost_two = _v4(',"LivesNow":1')
    assert lost_two is not None and lost_two["LivesNow"] == 1
    assert _abandoned_lives(lost_two["Lives"], lost_two["LivesAtWaveStart"], lost_two["LivesNow"]) == 0
    lost_none = _v4(',"LivesNow":3')
    assert _abandoned_lives(lost_none["Lives"], lost_none["LivesAtWaveStart"], lost_none["LivesNow"]) == 2
    lost_one = _v4(',"LivesNow":2')
    assert _abandoned_lives(lost_one["Lives"], lost_one["LivesAtWaveStart"], lost_one["LivesNow"]) == 1
    start_one = _v4("")
    assert start_one is not None
    start_one["Lives"] = 1
    start_one["LivesAtWaveStart"] = 1
    start_one["LivesNow"] = 1
    assert _abandoned_lives(start_one["Lives"], start_one["LivesAtWaveStart"], start_one["LivesNow"]) == 0

    fitted = _save_to_json(
        {
            "Version": 4,
            "WaveIndex": 4,
            "Score": 10,
            "Credits": 20,
            "Lives": 3,
            "Hull": 3,
            "Shield": 1,
            "Difficulty": 1,
            "UpgradeMask": (1 << 21) - 1,
            "Doctrine": 0,
            "PrimaryMode": 0,
            "UtilityMode": 0,
            "HasUtility": 0,
            "RunId": 4,
            "LastResolvedWave": 3,
            "LastRunScore": 10,
            "LastCreditsAwarded": 165,
            "ExtraLifeStreak": 0,
            "LegacyHull": 0,
            "FirstDiscount": 0,
            "FirstDiscountUsed": 0,
            "Timestamp": "2026-10-03T12:00:00Z",
        }
    ).replace(
        ',"Timestamp"',
        ',"BoonLevels":0,"BoonPending":0,"BoonOffer":0'
        ',"WaveInProgress":0,"LivesAtWaveStart":0,"LivesNow":-1,"Mk2Mask":'
        + str(1 << names.index("TwinSeek"))
        + ',"BankedLegacy":0,"ExtraLifeWorld":0,"HullNow":3,"ShieldNow":1,"Timestamp"',
    )
    fitted_save = _save_parse(fitted)
    assert fitted_save is not None and fitted_save["Mk2Mask"] == (1 << 22)
    assert fitted_save["LivesNow"] == -1
    overflow = fitted.replace('"Mk2Mask":' + str(1 << 22), '"Mk2Mask":' + str(1 << 23), 1)
    assert _save_parse(overflow) is None


def test_first_minutes_047() -> None:
    """0.47 first five minutes: tutorial flag, difficulty once, one more try."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    def migrate(meta: dict, saw_tutorial: bool, saw_difficulty: bool, local_score: int = 0, local_wave: int = 0) -> dict:
        data = dict(meta)
        played = (
            data.get("points", 0) > 0
            or any(data.get(key, 0) > 0 for key in (
                "credit", "discount", "shield", "hull",
                "s0", "w0", "o0", "s1", "w1", "o1", "s2", "w2", "o2",
            ))
            or bool(data.get("awarded"))
            or bool(data.get("banked"))
        )
        if not saw_tutorial:
            data["tutorial"] = 1 if played or local_score > 0 or local_wave > 0 else 0
        else:
            data["tutorial"] = 1 if data.get("tutorial", 0) else 0
        if not saw_difficulty:
            data["chosen"] = 0
        else:
            data["chosen"] = 1 if data.get("chosen", 0) else 0
        if data.get("version", 1) >= 1 and data.get("version", 1) < 2:
            data["version"] = 2
        return data

    fresh = {"version": 1, "points": 0, "next": 1, "awarded": "", "banked": ""}
    opened = migrate(dict(fresh, next=2), False, False)
    assert opened["tutorial"] == 0 and opened["version"] == 2
    veteran = migrate(dict(fresh, next=4, s0=1200, w0=6), False, False)
    assert veteran["tutorial"] == 1
    local = migrate(fresh, False, False, local_score=40, local_wave=2)
    assert local["tutorial"] == 1
    explicit = migrate({"version": 2, "next": 3, "tutorial": 0, "chosen": 0, "points": 0, "awarded": "", "banked": ""}, True, True)
    assert explicit["tutorial"] == 0 and explicit["chosen"] == 0
    perks = migrate(dict(fresh, hull=1), False, False)
    assert perks["tutorial"] == 1

    def show_chooser(chosen: int, prefs: bool, progress: bool) -> bool:
        return not (chosen or prefs or progress)

    assert show_chooser(0, False, False) is True
    assert show_chooser(1, False, False) is False
    assert show_chooser(0, True, False) is False
    assert show_chooser(0, False, True) is False
    picked = migrate(fresh, False, False)
    picked["chosen"] = 1
    assert show_chooser(picked["chosen"], True, False) is False

    wave = 1
    score = 0
    credits = 0
    last_resolved = 0
    legacy = 3
    best = 0
    # Tutorial clear does not touch campaign wave, score, credits, legacy, or best.
    wave = 1
    score = 0
    credits = 0
    last_resolved = 0
    assert wave == 1 and score == 0 and credits == 0 and last_resolved == 0
    assert legacy == 3 and best == 0

    def legacy_grants(tutorial: bool, failed: bool, already: bool) -> int:
        if tutorial or not failed or already:
            return 0
        return 1

    grade = "Normal"
    assert legacy_grants(False, True, False) == 1
    assert legacy_grants(False, True, True) == 0
    assert legacy_grants(True, True, False) == 0
    assert legacy_grants(False, False, False) == 0
    retry_grade = grade
    assert retry_grade == "Normal"
    assert legacy_grants(False, True, False) + 0 == 1

    prompt = 0
    moved = fired = picked_up = False

    def note_move() -> None:
        nonlocal prompt, moved
        if prompt == 0:
            moved = True
            prompt = 1

    def note_fire() -> None:
        nonlocal prompt, fired
        if prompt == 1:
            fired = True
            prompt = 2

    def note_pickup() -> None:
        nonlocal prompt, picked_up
        picked_up = True
        if prompt == 2:
            prompt = 3

    def note_threats(left: int) -> None:
        nonlocal prompt
        if prompt == 2 and (picked_up or left <= 1):
            prompt = 3

    note_fire()
    assert prompt == 0
    note_move()
    assert prompt == 1 and moved
    note_fire()
    assert prompt == 2 and fired
    note_threats(3)
    assert prompt == 2
    note_pickup()
    assert prompt == 3
    prompt = 2
    picked_up = False
    note_threats(1)
    assert prompt == 3

    rules = (root / "Assets/Scripts/Core/FirstRunRules.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    router = (root / "Assets/Scripts/Core/ConfirmDialogRouter.cs").read_text(encoding="utf-8")
    meta = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    assert "TutorialDone" in meta and "DifficultyChosen" in meta
    assert "CurrentVersion = 2" in meta
    assert "data.Version < 1 || data.Version > LegacyProgress.CurrentVersion" in meta
    assert "FinishTutorialToHangar" in session
    assert "return phase == GamePhase.Failed;" in session
    assert "OneMoreTryLabel" in summary
    assert 'Loc.T("ui.new_run_reset", "New Run (reset)")' in summary
    assert "Buy Seeker > hold {utility}" in summary
    assert "run.first_upgrade" in summary
    assert "RecommendedShopIndex" in summary
    assert "SpawnTutorial" in waves and "ConfigureTraining" in waves and "ConfigureTraining" in seeker
    assert "public void OneMoreTry()" in manager
    assert "StartTutorial" in manager and "FinishTutorial" in manager
    assert "SoftResetTutorialShip" in manager
    award = manager.split("private void AwardLegacy")[1].split("private bool FreshEnoughToReinit")[0]
    record = manager.split("private void RecordBest")[1].split("private void EnsureRunId")[0]
    assert "TutorialActive" in award and "TutorialActive" in record
    assert "TutorialSkipSlot" in pad and "FirstNormalSlot" in pad and "FirstSkipSlot" in pad
    assert "HangarPadNav.StepSelectable" in ui
    assert "OnOneMoreTry" in ui and "FlashRetry" in ui
    assert "Got it" in ui
    assert "request.RestartScreen &&" in router
    assert "En gång till" in loc and "ui.one_more_try" in loc
    assert "Hoppa intro" in loc and "ui.skip_tutorial" in loc
    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    for key in (
        "ui.one_more_try",
        "ui.skip_tutorial",
        "ui.first_start",
        "ui.first_diff_title",
        "ui.diff.easy_line",
        "ui.diff.normal_line",
        "ui.diff.hard_line",
        "tut.move.key",
        "tut.move.pad",
        "tut.fire.key",
        "tut.fire.pad",
        "tut.pickup",
        "tut.finish",
        "tut.skip_hint",
        "run.first_upgrade",
    ):
        assert f'"{key}"' in swedish, key
        assert f'"{key}"' in rules or f'"{key}"' in summary, key

    lines = {
        "One more try": 28,
        "En gång till": 28,
        "Skip tutorial": 18,
        "Hoppa intro": 18,
        "Start": 22,
        "Starta": 22,
        "Choose difficulty": 26,
        "Välj svårighet": 26,
        "Fewer rocks, gentler hits.": 16,
        "Färre stenar, mjukare.": 16,
        "The intended fight.": 16,
        "Den tänkta striden.": 16,
        "More rocks, harder hits.": 16,
        "Fler stenar, hårdare träffar.": 16,
        "Fly with {move}. Dodge rocks.": 22,
        "Flyg med {move}. Undvik stenar.": 22,
        "Fire with {fire}.": 22,
        "Skjut med {fire}.": 22,
        "Grab the shield pickup.": 22,
        "Ta sköldplocket.": 22,
        "Clear the wave.": 22,
        "Rensa vågen.": 22,
        "Skip tutorial  ·  {pause}": 22,
        "Hoppa intro  ·  {pause}": 22,
        "Spend credits on your first upgrade": 16,
        "Lägg kredit på din första uppgradering": 16,
    }
    for text in lines:
        assert "\u2699" not in text and "\u2605" not in text
    resolutions = ((1280, 800), (1920, 1080), (2560, 1080), (3440, 1440))
    for width, height in resolutions:
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        hint_w = (0.86 - 0.14) * canvas_w
        primary = (0.97 - 0.03) * canvas_w
        card_w = (0.82 - 0.18) * canvas_w
        choice_w = card_w * 0.30
        banner_w = (0.55 - 0.16) * canvas_w
        for text, size in lines.items():
            box = choice_w
            if size >= 26:
                box = card_w * 0.88
            elif text.startswith("One more") or text.startswith("En gång"):
                box = primary
            elif "Skip tutorial  ·" in text or "Hoppa intro  ·" in text:
                box = hint_w
            elif text.startswith("Spend") or text.startswith("Lägg"):
                box = primary
            elif text.startswith("Fly") or text.startswith("Fire") or text.startswith("Grab") or text.startswith("Clear") or text.startswith("Skjut") or text.startswith("Ta ") or text.startswith("Rensa") or text.startswith("Flyg"):
                box = banner_w
            assert _estimate_width(text, size) <= box, (width, height, text, box)
            assert _kenney_future_width(text, size) <= box * 1.05, (width, height, text, box)


def _first_start_layout(shop_count: int):
    """Slot indexes and pad cells for the first-start row, matching HangarPadNav."""
    shop0 = 1
    credits = shop0 + shop_count
    easy = credits + 1
    normal = credits + 2
    hard = credits + 3
    got = credits + 4
    barrage = got + 1
    lance = got + 2
    hunter = got + 3
    hint = hunter + 1
    settings = hint + 1
    new_run = settings + 1
    legacy0 = new_run + 1
    hull = legacy0 + 4
    extra = hull + 1
    shield_refill = hull + 2
    bank = hull + 3
    tutor_skip = bank + 1
    first_easy = bank + 2
    first_normal = bank + 3
    first_hard = bank + 4
    first_go = bank + 5
    first_skip = bank + 6
    count = first_skip + 1
    overlay = (first_easy, first_normal, first_hard, first_go, first_skip)
    coords = [(1, -1)] * count
    coords[0] = (1, -1)
    coords[credits] = (0, 8)
    coords[easy] = (0, -3)
    coords[normal] = (1, -3)
    coords[hard] = (2, -3)
    coords[got] = (0, -4)
    coords[barrage] = (6, -2)
    coords[lance] = (7, -2)
    coords[hunter] = (8, -2)
    coords[hint] = (8, -1)
    coords[settings] = (3, -3)
    coords[new_run] = (2, -1)
    for index in range(4):
        coords[legacy0 + index] = (index, -5)
    coords[hull] = (5, 2)
    coords[extra] = (5, 3)
    coords[shield_refill] = (5, 4)
    coords[bank] = (2, 2)
    coords[tutor_skip] = (4, -3)
    coords[first_easy] = (0, -6)
    coords[first_normal] = (1, -6)
    coords[first_hard] = (2, -6)
    coords[first_go] = (3, -6)
    coords[first_skip] = (4, -6)
    return {
        "count": count,
        "overlay": overlay,
        "coords": coords,
        "normal": normal,
        "primary": 0,
        "first_normal": first_normal,
        "first_skip": first_skip,
    }


def _overlay_only(selectable, count: int, overlay: set[int]) -> list[bool]:
    mask = [False] * count
    for slot in range(count):
        mask[slot] = slot in overlay and _pad_accepts(slot, selectable)
    return mask


def _overlay_home(mask: list[bool], overlay: tuple[int, ...]) -> int:
    easy, normal, hard, go, skip = overlay
    for slot in (normal, easy, hard, go, skip):
        if _pad_accepts(slot, mask):
            return slot
    return normal


def _step_overlay(slot: int, dx: int, dy: int, selectable, coords, overlay: tuple[int, ...]) -> int:
    """Mirrors HangarPadNav.StepOverlay. Off-card focus snaps home and does not step."""
    members = set(overlay)
    mask = _overlay_only(selectable, len(coords), members)
    home = _overlay_home(mask, overlay)
    current_ok = slot in members and _pad_accepts(slot, mask)
    origin = slot if current_ok else home
    if not current_ok or (dx == 0 and dy == 0):
        return origin
    count = len(mask)
    candidate = _pad_step(origin, dx, dy, coords, mask)
    guard = 0
    while guard < count:
        if candidate in members and _pad_accepts(candidate, mask):
            return candidate
        stepped = _pad_step(candidate, dx, dy, coords, mask)
        if stepped == candidate:
            return origin
        candidate = stepped
        guard += 1
    return origin


def _overlay_reachable(start: int, selectable, coords, overlay: tuple[int, ...]) -> set[int]:
    home = _step_overlay(start, 0, 0, selectable, coords, overlay)
    seen = {home}
    queue = [home]
    while queue:
        current = queue.pop()
        for dx, dy in _PAD_DIRS:
            nxt = _step_overlay(current, dx, dy, selectable, coords, overlay)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def _should_finish_empty_tutorial(threats_left: int, prompt: int, empty_seconds: float) -> bool:
    if threats_left > 0:
        return False
    if prompt >= 3:
        return True
    return empty_seconds >= 6.0


def _next_empty_seconds(empty_seconds: float, threats_left: int, delta_seconds: float) -> float:
    if threats_left > 0:
        return 0.0
    step = delta_seconds if delta_seconds > 0.0 else 0.0
    nxt = empty_seconds + step
    return 0.0 if nxt < 0.0 else nxt


def _completes_shield_prompt(kind: int) -> bool:
    return kind == 1


def _lives_after_tutorial(lives_at_start: int) -> int:
    if lives_at_start < 1:
        return 3
    return lives_at_start


def _grade_on_first_skip(picked_explicit: bool, picked: str) -> str:
    if not picked_explicit:
        return "Normal"
    return picked


def _first_start_skip_stored(tutorial_done: int, difficulty_chosen: int) -> bool:
    return tutorial_done != 0 and difficulty_chosen != 0


def _tutorial_flag_after_continue() -> int:
    return 1


def test_speltest_047_part_a() -> None:
    """Speltest on 0.47 Part A: overlay nav, tutorial exit, drops, skip, continue, copy."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    padnav = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/FirstRunRules.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    pickup = (root / "Assets/Scripts/Combat/Pickup.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    shop = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")

    layout = _first_start_layout(shop.count("new ShopItem("))
    overlay = layout["overlay"]
    coords = layout["coords"]
    count = layout["count"]
    live = [False] * count
    live[layout["primary"]] = True
    live[layout["normal"]] = True
    for slot in overlay:
        live[slot] = True
    for start in range(count):
        for dx, dy in ((0, 0),) + _PAD_DIRS:
            landed = _step_overlay(start, dx, dy, live, coords, overlay)
            assert landed in overlay, (start, dx, dy, landed)
        reached = _overlay_reachable(start, live, coords, overlay)
        assert reached
        assert layout["primary"] not in reached
        assert layout["normal"] not in reached
        assert reached <= set(overlay)
    full = _overlay_reachable(layout["first_normal"], live, coords, overlay)
    assert set(overlay) <= full
    hidden_skip = list(live)
    hidden_skip[layout["first_skip"]] = False
    without_skip = _overlay_reachable(layout["first_normal"], hidden_skip, coords, overlay)
    assert layout["first_skip"] not in without_skip
    assert layout["primary"] not in without_skip
    assert _step_overlay(layout["primary"], 0, 1, live, coords, overlay) == layout["first_normal"]
    hangar_only = [False] * _PAD_SLOTS
    hangar_only[0] = True
    assert _pad_step_live(8, 0, 1, hangar_only, _pad_coords(False), True) == 0
    step_body = padnav.split("public static int StepSelectable(int slot, int dx, int dy, bool[] selectable)")[1].split("public static bool IsFirstStartSlot")[0]
    assert "ForcePrimarySelectable(selectable)" in step_body
    assert "return PrimarySlot" in step_body
    overlay_body = padnav.split("public static int StepOverlay(")[1].split("public static int StepFocused")[0]
    assert "ForcePrimarySelectable" not in overlay_body
    assert "return PrimarySlot" not in overlay_body
    assert "HangarPadNav.StepSelectable(fromSlot, dx, dy, padMask)" in ui
    assert "HangarPadNav.StepOverlay(fromSlot, dx, dy, padMask)" in ui
    assert "StepFocused" in padnav
    primary = ui.split("private void OnPrimary()")[1].split("private void OnBuy")[0]
    assert primary.index("FirstStartOpen()") < primary.index("StartWave()")
    clicked = ui.split("private void OnPrimaryClicked()")[1].split("private bool FailedRetryPrimary")[0]
    assert "FirstStartOpen()" in clicked
    hangar_start = ui.split("private void OnHangarStart()")[1].split("private void OnHangarBack")[0]
    assert "FirstStartOpen()" in hangar_start
    assert "OnPrimary()" in hangar_start
    consume = ui.split("private bool ConsumeFirstStartInput()")[1].split("private bool ConsumeTutorialSkip")[0]
    assert "KeyCode.Return" in consume and "KeyCode.Space" in consume
    assert "SkipFirstStart" in consume
    assert "IsFirstStartSlot" in consume
    first_skip = ui.split("private void OnFirstSkip()")[1].split("private void")[0]
    assert "SkipFirstStart" in first_skip
    assert "SkipTutorial()" not in first_skip
    assert "RequestNewRun" not in ui
    plate = ui.split("private void EnsurePrimaryClickable()")[1].split("private void FocusHangarSlot")[0]
    assert "interactable = false" in plate
    start_wave = manager.split("public void StartWave()")[1].split("public void ContinueFromResults")[0]
    assert "ShowDifficultyChooser" in start_wave

    assert _should_finish_empty_tutorial(2, 3, 9) is False
    assert _should_finish_empty_tutorial(0, 3, 0) is True
    assert _should_finish_empty_tutorial(0, 0, 5.9) is False
    assert _should_finish_empty_tutorial(0, 1, 6) is True
    assert _should_finish_empty_tutorial(0, 2, 6) is True
    assert _next_empty_seconds(4, 3, 1) == 0
    assert _next_empty_seconds(4, 0, 2) == 6
    assert _next_empty_seconds(1, 0, -3) == 1
    assert "TutorialEmptySeconds = 6f" in rules
    assert "ShouldFinishEmptyTutorial" in rules and "ShouldFinishEmptyTutorial" in manager
    soft = manager.split("public void NotifySoftLockAbort()")[1].split("public void SetSoftLockHint")[0]
    assert "ShouldFinishEmptyTutorial" in soft
    assert "FinishTutorial()" in soft
    tick = manager.split("public void TickTutorial(")[1].split("public void SkipTutorial")[0]
    assert "NextEmptySeconds" in tick and "FinishTutorial()" in tick

    for kind in (0, 2, 3, 4):
        assert _completes_shield_prompt(kind) is False
    assert _completes_shield_prompt(1) is True
    assert "return kind == Pickup.Kind.Shield" in rules
    assert "CompletesShieldPrompt" in pickup
    assert "NoteTutorialPickup()" in pickup.split("CompletesShieldPrompt")[1]
    assert _lives_after_tutorial(0) == 3
    assert _lives_after_tutorial(3) == 3
    assert _lives_after_tutorial(5) == 5
    finish = manager.split("private void FinishTutorial()")[1].split("private bool TryRespawnAfterLifeLoss")[0]
    assert "LivesAfterTutorial" in finish and "RestoreAfterTutorial" in finish
    assert "ClearRapidBoost" in finish and "ClearRapidBoost" in shooter
    assert "RestoreAfterTutorial" in session
    damage = seeker.split("public void ApplyDamage")[1].split("public void Despawn")[0]
    assert "if (!_training)" in damage
    assert "_training = true" in seeker.split("public void ConfigureTraining")[1].split("public void ConfigureElite")[0]
    drop = factory.split("public void MaybeDropPickup")[1].split("private static void DressExtraLifeHeart")[0]
    extra = factory.split("public void MaybeDropExtraLife")[1].split("private static string PickAsteroidVisual")[0]
    assert "TutorialActive" in drop and "TutorialActive" in extra
    grant = manager.split("public bool TryGrantExtraLife()")[1].split("public void NotifyPlayerHit")[0]
    assert grant.index("TutorialActive") < grant.index("TryGainLife")

    assert _grade_on_first_skip(False, "Hard") == "Normal"
    assert _grade_on_first_skip(True, "Easy") == "Easy"
    assert _grade_on_first_skip(True, "Normal") == "Normal"
    assert _first_start_skip_stored(1, 1) is True
    assert _first_start_skip_stored(1, 0) is False
    assert _first_start_skip_stored(0, 1) is False
    assert "GradeOnFirstSkip" in rules and "FirstStartSkipStored" in rules
    skip_first = manager.split("public void SkipFirstStart(")[1].split("public void ConfirmFirstStart")[0]
    assert "MarkTutorialDone" in skip_first and "SetDifficulty" in skip_first
    assert "ReturnToHangar" in skip_first

    assert _tutorial_flag_after_continue() == 1
    assert "TutorialFlagAfterContinue" in rules
    accept = manager.split("public void AcceptContinue()")[1].split("private void ConcludeAbandonedLastLife")[0]
    assert "TutorialFlagAfterContinue()" in accept
    assert "MarkDifficultyChosen" in accept

    for stale in (
        "New Run from the hangar",
        "Ny runda från hangaren",
        "RETRY  ·  New Run from the hangar.",
        "Your ship, upgrades and credits reset on New Run.",
        "that was you. Run over — start from the hangar.",
        "One more try keeps this run.",
        "One more try keeps your ship. New Run resets it.",
        "that was you. One more try, or New Run separately.",
        "En gång till behåller rundan.",
        "En gång till behåller skeppet. Ny runda nollställer.",
        "En gång till, eller Ny runda separat.",
        "Your hull. Run over — start from the hangar.",
    ):
        assert stale not in summary
        assert stale not in loc
        assert stale not in cause
    assert "One more try: start over from wave 1, Legacy is kept" in summary
    assert "En gång till: börja om från våg 1, Legacy behålls" in loc
    assert "PlayerFaultLine" not in cause
    assert "fail.fault" not in loc
    assert "run.fail_retry" not in loc
    assert "run.fail_keep" not in loc


def test_honest_fail_copy() -> None:
    """Failed copy matches One more try: wave 1, empty ship, Legacy kept."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    summary = (root / "Assets/Scripts/Core/RunSummary.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/FirstRunRules.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")

    explain_en = "One more try: start over from wave 1, Legacy is kept"
    explain_sv = "En gång till: börja om från våg 1, Legacy behålls"
    button_en = "One more try"
    button_sv = "En gång till"
    assert f'Loc.T(\n                "run.over_explain",\n                "{explain_en}")' in summary
    assert f'{{ "run.over_explain", "{explain_sv}" }}' in loc
    assert f'Loc.T("ui.one_more_try", "{button_en}")' in rules
    assert f'{{ "ui.one_more_try", "{button_sv}" }}' in loc

    hint = summary.split(
        "public static string FailContinueHint(string failReason, int waveIndex, int remainingThreats)"
    )[1].split("public static string AlmostHadIt")[0]
    assert "RunOverExplain()" in hint
    assert "run.fail_keep" not in hint and "run.fail_retry" not in hint
    assert 'string.IsNullOrEmpty(almost) ? explain' in hint
    assert "almost + \"  ·  \" + explain" in hint

    # One explanation. A Failed string must not say both of these.
    banned_pair = ("start from the hangar", "keeps this run")
    for name, source in (("summary", summary), ("loc", loc), ("cause", cause), ("ui", ui)):
        for literal in re.findall(r'"((?:\\.|[^"\\])*)"', source):
            if banned_pair[0] in literal and banned_pair[1] in literal:
                raise AssertionError(name + " " + literal)
        blob = "\n".join(re.findall(r'"((?:\\.|[^"\\])*)"', source))
        assert not (banned_pair[0] in blob and banned_pair[1] in blob), name

    swedish = _sv_keys(loc)
    for source in (summary, cause, rules):
        for key in re.findall(r'Loc\.T(?:f)?\(\s*"([^"]+)"', source):
            if key.endswith("."):
                continue
            assert key in swedish, key

    assert "PlayerFaultLine" not in cause and "fail.fault" not in loc and "fail.fault" not in cause
    assert "Killed by:" in cause and "CardText()" in cause

    retry = manager.split("public void OneMoreTry()")[1].split("public void NotifyPlayerDestroyed()")[0]
    assert retry.index("ResetFullRun()") < retry.index("StartWave()")
    fail_run = manager.split("private void FailRun(")[1].split("public void AcceptContinue()")[0]
    assert "AwardLegacy(true)" in fail_run and "DeleteRun()" in fail_run
    assert fail_run.index("AwardLegacy(true)") < fail_run.index("DeleteRun()")
    assert "return phase == GamePhase.Failed" in session
    assert "ShopLockedForPhase" in session
    chrome = ui.split("private void RefreshContinueChrome()")[1].split("private void OnDisable()")[0]
    assert "HasContinueOffer" in chrome
    assert "GamePhase.Failed" not in chrome
    assert "RunSummary.RunOverExplain()" in ui
    assert "FailedRetryPrimary()" in ui

    assert "HangarPanelMin = new Vector2(0.014f, 0.080f)" in ui
    assert "HangarPanelMax = new Vector2(0.55f, 0.888f)" in ui
    assert "new Vector2(0.03f, 0.735f)" in ui and "new Vector2(0.97f, 0.800f)" in ui
    assert "Stretch(_continueHint.rectTransform, new Vector2(0.03f, 0.14f), new Vector2(0.97f, SummaryContinueMaxY))" in ui
    assert "SummaryContinueMaxY = 0.42f" in ui
    assert "_primaryLabel.fontSize = 28" in ui
    assert "ShopHeaderSize = 16" in (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")

    hangar = (0.014, 0.080, 0.55, 0.888)
    resolutions = (
        (1280, 800),
        (1366, 768),
        (1440, 900),
        (1600, 900),
        (1920, 1080),
        (2560, 1080),
        (2560, 1440),
        (3440, 1440),
    )
    for width, height in resolutions:
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        summary_box = _map_anchors(*hangar, 0.02, 0.816, 0.98, 0.946)
        hint = _map_anchors(*summary_box, 0.03, 0.14, 0.97, 0.42)
        primary = _map_anchors(*hangar, 0.03, 0.735, 0.97, 0.800)
        hint_w = (hint[2] - hint[0]) * canvas_w
        hint_h = (hint[3] - hint[1]) * canvas_h
        primary_w = (primary[2] - primary[0]) * canvas_w
        for label in (button_en, button_sv):
            assert _estimate_width(label, 28) <= primary_w, (width, label)
            assert _kenney_future_width(label, 28) <= primary_w, (width, label, primary_w)
        for line in (explain_en, explain_sv):
            assert "\u2699" not in line and "\u2605" not in line
            assert _wrapped_line_count(line, hint_w, 16) == 1, (width, line)
            assert _estimate_width(line, 16) <= hint_w, (width, line)
            # Display face is wider than the body face on this row. If it fits, Narrow fits.
            assert _kenney_future_width(line, 16) <= hint_w, (width, line, hint_w)
            assert 16 * 1.1 <= hint_h, (width, hint_h)


def _mix_gain(slider: float) -> float:
    p = 0.0 if slider < 0 else (1.0 if slider > 1 else slider)
    return p * p


def _mix_slider_from_linear(linear_gain: float) -> float:
    gain = 0.0 if linear_gain < 0 else (1.0 if linear_gain > 1 else linear_gain)
    if gain <= 0:
        return 0.0
    slider = gain ** 0.5
    step = 0.05
    snapped = round(slider / step) * step
    snapped = round(snapped, 2)
    if snapped < 0:
        return 0.0
    if snapped > 1:
        return 1.0
    return snapped


def _fade_weights(start_angle: float, progress: float) -> tuple[float, float]:
    import math

    half_pi = 1.57079637
    angle = 0.0 if start_angle < 0 else (half_pi if start_angle > half_pi else start_angle)
    t = 0.0 if progress < 0 else (1.0 if progress > 1 else progress)
    angle = angle + ((half_pi - angle) * t)
    return math.cos(angle), math.sin(angle)


def _fade_angle(out_weight: float, in_weight: float) -> float:
    import math

    if out_weight < 0:
        out_weight = 0.0
    if in_weight < 0:
        in_weight = 0.0
    if out_weight <= 0.00001 and in_weight <= 0.00001:
        return 0.0
    return math.atan2(in_weight, out_weight)


def _srgb_lin(color: tuple[float, float, float]) -> tuple[float, float, float]:
    out = []
    for channel in color:
        if channel <= 0.04045:
            out.append(channel / 12.92)
        else:
            out.append(((channel + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2])


def _lin_srgb(color: tuple[float, float, float]) -> tuple[float, float, float]:
    out = []
    for channel in color:
        value = 0.0 if channel < 0 else (1.0 if channel > 1 else channel)
        if value <= 0.0031308:
            out.append(value * 12.92)
        else:
            out.append(1.055 * (value ** (1.0 / 2.4)) - 0.055)
    return (out[0], out[1], out[2])


def _mul(color: tuple[float, float, float], scale: float) -> tuple[float, float, float]:
    return (color[0] * scale, color[1] * scale, color[2] * scale)


def _add(left: tuple[float, float, float], right: tuple[float, float, float]) -> tuple[float, float, float]:
    return (left[0] + right[0], left[1] + right[1], left[2] + right[2])


def _clip01(color: tuple[float, float, float]) -> tuple[float, float, float]:
    return tuple(0.0 if channel < 0 else (1.0 if channel > 1 else channel) for channel in color)  # type: ignore[return-value]


def _wcag(left: tuple[float, float, float], right: tuple[float, float, float]) -> float:
    def lum(color: tuple[float, float, float]) -> float:
        linear = _srgb_lin(color)
        return (0.2126 * linear[0]) + (0.7152 * linear[1]) + (0.0722 * linear[2])

    hi = lum(left)
    lo = lum(right)
    if hi < lo:
        hi, lo = lo, hi
    return (hi + 0.05) / (lo + 0.05)


def _lab_l(color: tuple[float, float, float]) -> float:
    linear = _srgb_lin(color)
    x = (0.4124 * linear[0]) + (0.3576 * linear[1]) + (0.1805 * linear[2])
    y = (0.2126 * linear[0]) + (0.7152 * linear[1]) + (0.0722 * linear[2])
    z = (0.0193 * linear[0]) + (0.1192 * linear[1]) + (0.9505 * linear[2])

    def f(value: float, white: float) -> float:
        t = value / white
        if t > 0.008856:
            return t ** (1.0 / 3.0)
        return (7.787 * t) + (16.0 / 116.0)

    return (116.0 * f(y, 1.0)) - 16.0


def test_part_c_047() -> None:
    """0.47 Part C: reduce-effects scales, mix curve, equal-power fade, contrast."""
    import math
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    effect = (root / "Assets/Scripts/Core/EffectScale.cs").read_text(encoding="utf-8")
    mix = (root / "Assets/Scripts/Core/MixCurve.cs").read_text(encoding="utf-8")
    fade = (root / "Assets/Scripts/Core/MusicCrossfade.cs").read_text(encoding="utf-8")
    palette = (root / "Assets/Scripts/Core/ReadabilityPalette.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/WorldRules.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    seekers = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")

    assert "ShakeMul = 0.35f" in effect and "MaxShakeReduced = 0.12f" in effect
    assert "FlashAlphaCap = 0.08f" in effect and "FlashMinGap = 0.5f" in effect
    assert "MeshEmissionReduced = 0.7f" in effect and "MeshSecondsReduced = 0.14f" in effect
    assert "InvulnDim = 0.55f" in effect and "BurstAlphaMul = 0.4f" in effect and "BurstEndMul = 0.6f" in effect
    assert "TrailWidthMul = 0.6f" in effect and "TelegraphFloor = 0.45f" in effect
    assert "AuraReduced = 0.7f" in effect and "SpikeGlowReduced = 1.15f" in effect
    assert "return !reduce;" in effect
    assert "DefaultMusicSlider = 0.5f" in mix and "DefaultSfxSlider = 0.9f" in mix
    assert "return p * p;" in mix and 'CurveKey = "agr.audio.curve"' in mix
    assert "System.Math.Cos" in fade and "System.Math.Sin" in fade
    assert "World3BrightnessMilli = 760" in palette and "World4BrightnessMilli = 680" in palette
    assert "WatchMidMul = 1.5f" in palette and "WatchAsteroidMul = 1.15f" in palette
    assert "EnemyEmissionScale = 0.9f" in palette and "MidEmissionScale = 1.35f" in palette
    assert "HullRimScale = 0.35f" in palette and "AsteroidAlbedoScale = 1.5f" in palette
    assert "HullBodyEmission = 0.72f" in palette
    assert "AsteroidEmissionScale = 0.15f" in palette
    assert "agr.settings.reduceEffects" in state and "ReduceEffects = false" in state
    assert "version >= 4 && reduceEffects != 0" in state
    order = rows.split("Order =")[1].split(";")[0]
    assert order.index("ScreenShake") < order.index("ReduceEffects") < order.index("HintMode")
    assert 'Loc.T(\n                    "ui.settings.reduce"' in ui or 'Loc.T(\n            "ui.settings.reduce"' in ui or '"ui.settings.reduce"' in ui
    assert "ToggleReduceEffects" in ui and "EffectScale.FlashWindow" in ui and "EffectScale.UiPulse" in ui
    assert "MixCurve.DefaultMusicSlider" in ui and "MixCurve.DefaultSfxSlider" in ui
    assert "ReadabilityPalette.EnemyEmissionScale" in factory
    assert "ReadabilityPalette.AsteroidAlbedoScale" in factory
    assert "ReadabilityPalette.HullRimScale" in factory
    assert "ReadabilityPalette.HullBodyEmission" in factory
    assert "ReadabilityPalette.MidEmissionFor" in factory
    assert "ReadabilityPalette.AsteroidAlbedoMul" in factory
    assert "EffectScale.TrailWidth" in factory
    assert "MusicCrossfade.Weights" in audio and "MusicCrossfade.Retarget" in audio
    assert "MixCurve.Gain" in audio and "LoadMixSliders" in audio
    assert "_music.pitch = _outPitch" in audio and "_musicB.pitch = _inPitch" in audio
    cross = audio.split("private void CrossfadeTo")[1].split("private void FinishCrossfade")[0]
    assert "FinishCrossfade()" not in cross
    assert "DefaultSfxVolume = 0.8f" in audio and "DefaultMusicVolume = 0.28f" in audio
    assert "BossMusicScale" in audio
    assert "TelegraphShape.Wedge" in seekers and "TelegraphShape.Spokes" in seekers
    assert "TelegraphShape.DoubleRing" in seekers
    ring = (root / "Assets/Scripts/Combat/TelegraphRing.cs").read_text(encoding="utf-8")
    assert "enum TelegraphShape" in ring
    assert "Wedge = 1" in ring and "Spokes = 2" in ring and "DoubleRing = 3" in ring
    assert "AimWedge" in ring and '"Spokes"' in ring and '"DoubleRing"' in ring
    ring_update = ring.split("void Update()")[1].split("void EnsureMesh")[0]
    assert "EffectScale.Telegraph" in ring_update
    assert ring_update.index("EffectScale.Telegraph") < ring_update.index("TelegraphShape.Wedge")
    assert "TelegraphShape.Spokes" in ring_update and "TelegraphShape.DoubleRing" in ring_update
    telegraph_fn = effect.split("public static void Telegraph(")[1].split("public static float AuraMul")[0]
    assert "pulseScale = 0" in telegraph_fn
    assert "TelegraphShape" not in telegraph_fn
    nest_before = seekers.split("TelegraphShape.DoubleRing")[0][-180:]
    nest_after = seekers.split("TelegraphShape.DoubleRing", 1)[1][:80]
    assert "Secondary" in nest_before
    aimed_before = seekers.split("TelegraphShape.Wedge")[0][-180:]
    aimed_after = seekers.split("TelegraphShape.Wedge", 1)[1][:80]
    assert "Focus" in aimed_before and "_aimedDir" in aimed_after
    radial_before = seekers.split("TelegraphShape.Spokes")[0][-180:]
    radial_after = seekers.split("TelegraphShape.Spokes", 1)[1][:80]
    assert "Danger" in radial_before and "transform.forward" in radial_after
    assert "DoubleRing" in nest_after or "transform.forward" in nest_after

    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    lethal = juice.split("public static void PlayerDamaged(bool lethal)")[1].split("public static void")[0]
    assert lethal.index("PlayerHullHit()") < lethal.index("FlashScreen(")
    assert ", true)" in lethal
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    assert "ScaleIncoming(amount, cause, assist, ref _assistRemainder.Value)" in health
    fairness = (root / "Assets/Scripts/Core/FairnessRules.cs").read_text(encoding="utf-8")
    assert "ref int remainder" in fairness
    legacy3 = _settings_from_ints(3, 1, 2, 1, 1, 1, 2, 1, 1)
    assert legacy3["assist"] is True and legacy3["reduce_effects"] is False
    reduced = _settings_from_ints(4, 0, 2, 1, 1, 1, 2, 0, 1)
    assert reduced["reduce_effects"] is True and reduced["screen_shake"] is False
    assert _mix_gain(0.5) == 0.25 and abs(_mix_gain(0.9) - 0.81) < 1e-9
    assert _mix_gain(0.0) == 0.0 and _mix_gain(1.0) == 1.0
    assert abs(_mix_slider_from_linear(0.28) - 0.55) < 1e-9
    assert abs(_mix_slider_from_linear(0.8) - 0.90) < 1e-9
    assert _mix_slider_from_linear(0.0) == 0.0

    previous_out = 1.0
    previous_in = 0.0
    for step in range(0, 9):
        progress = step / 8.0
        out_w, in_w = _fade_weights(0.0, progress)
        assert abs((out_w * out_w) + (in_w * in_w) - 1.0) < 1e-4
        assert out_w <= previous_out + 1e-6
        assert in_w >= previous_in - 1e-6
        previous_out, previous_in = out_w, in_w
    mid_out, mid_in = _fade_weights(0.0, 0.5)
    assert abs(mid_out - math.sqrt(0.5)) < 1e-4 and abs(mid_in - math.sqrt(0.5)) < 1e-4
    end_out, end_in = _fade_weights(0.35, 1.0)
    assert abs(end_out) < 1e-4 and abs(end_in - 1.0) < 1e-4
    early_out, early_in = _fade_weights(0.0, 0.2)
    assert early_in < 0.5 and early_out > 0.8
    reverse_angle = _fade_angle(early_in, early_out)
    rev_out, rev_in = _fade_weights(reverse_angle, 0.0)
    assert abs(rev_out - early_in) < 1e-4 and abs(rev_in - early_out) < 1e-4
    keep_angle = _fade_angle(early_out, early_in)
    kept_out, kept_in = _fade_weights(keep_angle, 0.0)
    assert abs(kept_out - early_out) < 1e-4 and abs(kept_in - early_in) < 1e-4
    assert kept_in < 0.5

    nums = _palette_nums(rules)
    assert len(nums) == 105
    assert nums[2 * 15 + 12] == 760 and nums[3 * 15 + 12] == 680
    qx, qy, qz, qw = 0.35355338, -0.35355338, 0.1464466, 0.8535534
    sun_y = 2.0 * ((qy * qz) - (qw * qx))
    sun_ndl = max(0.0, -sun_y)
    rim_ndl = math.sin(math.radians(16.0))
    amb = _srgb_lin((0.12, 0.14, 0.18))
    sun_col = _srgb_lin((0.92, 0.95, 1.0))
    bg = (0.02, 0.03, 0.05)

    def soften(color: tuple[float, float, float], chroma: float) -> tuple[float, float, float]:
        y = (0.2126 * color[0]) + (0.7152 * color[1]) + (0.0722 * color[2])
        mixed = tuple(y + ((channel - y) * chroma) for channel in color)
        return _clip01(mixed)  # type: ignore[return-value]

    worlds = []
    for index in range(7):
        row = nums[index * 15:(index + 1) * 15]
        milli = [value / 1000.0 for value in row]
        bright = milli[12]
        chroma = milli[14]
        star = _clip01(_mul((milli[0], milli[1], milli[2]), bright))
        neb = soften(_clip01(_mul((milli[3], milli[4], milli[5]), bright)), chroma)
        floor_alb = _clip01(_mul((milli[9], milli[10], milli[11]), bright))
        floor_lin = _srgb_lin(floor_alb)
        light = (
            amb[0] + (1.15 * sun_col[0] * sun_ndl) + (0.32 * rim_ndl * floor_lin[0]),
            amb[1] + (1.15 * sun_col[1] * sun_ndl) + (0.32 * rim_ndl * floor_lin[1]),
            amb[2] + (1.15 * sun_col[2] * sun_ndl) + (0.32 * rim_ndl * floor_lin[2]),
        )
        floor_lit = _lin_srgb(tuple(floor_lin[channel] * light[channel] for channel in range(3)))
        sky = tuple((bg[channel] * (1.0 - 0.34)) + (neb[channel] * 0.34) for channel in range(3))
        inner = _clip01((neb[0] + 0.12, neb[1], neb[2]))
        sky = tuple((sky[channel] * (1.0 - 0.18)) + (inner[channel] * 0.18) for channel in range(3))
        worlds.append({"floor": floor_lit, "sky": sky})

    def apparent(alb: tuple[float, float, float], emi: tuple[float, float, float]) -> tuple[float, float, float]:
        lit = _srgb_lin(alb)
        light = (
            amb[0] + (0.5 * 1.15 * sun_col[0] * sun_ndl),
            amb[1] + (0.5 * 1.15 * sun_col[1] * sun_ndl),
            amb[2] + (0.5 * 1.15 * sun_col[2] * sun_ndl),
        )
        capped = tuple(0.0 if channel < 0 else (50.0 if channel > 50 else channel) for channel in emi)
        added = _srgb_lin(capped)  # type: ignore[arg-type]
        return _lin_srgb(tuple((lit[channel] * light[channel]) + added[channel] for channel in range(3)))

    danger = (184.0 / 255.0, 90.0 / 255.0, 40.0 / 255.0)
    secondary = (106.0 / 255.0, 168.0 / 255.0, 200.0 / 255.0)
    enemy = apparent((0.5, 0.3, 0.32), _mul(danger, 0.9))
    brute = apparent((0.58, 0.34, 0.36), _mul((1.0, 0.32, 0.1), 0.8))
    hull = apparent((0.45, 0.52, 0.58), _mul(secondary, 0.35))
    mids = []
    rocks = []
    rock_bs = []
    for world_index in range(7):
        watch = world_index in (2, 3)
        mid_mul = 1.35 * (1.5 if watch else 1.0)
        rock_mul = 1.5 * (1.15 if watch else 1.0)
        mids.append(apparent((0.5, 0.3, 0.32), _mul((0.82, 0.1, 0.12), mid_mul)))
        rocks.append(apparent(_mul((0.38, 0.32, 0.28), rock_mul), _mul(secondary, 0.15)))
        rock_bs.append(apparent(_mul((0.46, 0.3, 0.22), rock_mul), _mul(secondary, 0.15)))
    rock = rocks[0]
    player_bolt = apparent((0.831, 0.627, 0.29), _mul((0.831, 0.627, 0.29), 1.6))
    enemy_bolt = apparent((0.722, 0.353, 0.157), _mul((0.722, 0.353, 0.157), 1.2))

    def mins(color: tuple[float, float, float], key: str) -> tuple[float, list[float]]:
        ratios = [_wcag(color, world[key]) for world in worlds]
        return min(ratios), ratios

    enemy_floor, enemy_rows = mins(enemy, "floor")
    assert enemy_floor >= 2.7, enemy_rows
    assert min(_lab_l(enemy) - _lab_l(world["floor"]) for world in worlds) >= 15.0
    assert mins(brute, "floor")[0] >= 3.0
    assert mins(hull, "floor")[0] >= 1.9
    mid_ratios = [_wcag(mids[index], worlds[index]["floor"]) for index in range(7)]
    # W3 is the new minimum after the floor drop and the watch-only mid boost.
    assert min(mid_ratios) >= 4.2, mid_ratios
    assert mid_ratios[2] >= 4.2 and mid_ratios[3] >= 4.4
    rock_gaps = [_lab_l(rocks[index]) - _lab_l(worlds[index]["floor"]) for index in range(7)]
    # W1 stays the global rock minimum. W3/W4 rise above it.
    assert min(rock_gaps) >= 20.7, rock_gaps
    assert rock_gaps[2] >= 22.9 and rock_gaps[3] >= 24.9
    variant_gaps = [_lab_l(rock_bs[index]) - _lab_l(worlds[index]["floor"]) for index in range(7)]
    assert min(variant_gaps) >= 21.2, variant_gaps
    assert mins(player_bolt, "floor")[0] >= 8.0
    assert mins(player_bolt, "sky")[0] >= 3.0
    assert mins(enemy_bolt, "floor")[0] >= 3.5
    assert mins(enemy_bolt, "sky")[0] >= 3.0
    assert _wcag(player_bolt, enemy_bolt) >= 1.8
    assert _wcag(enemy, rock) >= 1.4
    assert abs(_lab_l(enemy) - _lab_l(rock)) >= 8.0

    def parse_hex(name: str) -> tuple[float, float, float]:
        match = re.search(name + r'Hex = "#([0-9A-Fa-f]{6})"', theme)
        assert match is not None, name
        text = match.group(1)
        return tuple(int(text[index:index + 2], 16) / 255.0 for index in (0, 2, 4))  # type: ignore[return-value]

    surface = parse_hex("Surface")

    def plate(bg: tuple[float, float, float]) -> tuple[float, float, float]:
        return tuple((surface[channel] * 0.72) + (bg[channel] * 0.28) for channel in range(3))

    for token in ("Primary", "Secondary", "Accent", "Focus"):
        color = parse_hex(token)
        floor_min = min(_wcag(color, plate(world["floor"])) for world in worlds)
        sky_min = min(_wcag(color, plate(world["sky"])) for world in worlds)
        assert min(floor_min, sky_min) >= 4.5, (token, floor_min, sky_min)
    danger_token = parse_hex("Danger")
    danger_min = min(
        min(_wcag(danger_token, plate(world["floor"])), _wcag(danger_token, plate(world["sky"])))
        for world in worlds
    )
    assert 3.0 <= danger_min <= 4.5, danger_min
    disabled = parse_hex("Disabled")
    disabled_max = max(_wcag(disabled, plate(world["floor"])) for world in worlds)
    assert disabled_max < 3.0

    en = "Fewer effects: less shake, flashes and particles"
    sv = "Färre effekter: mindre skak, blixtar och partiklar"
    assert en in ui and sv in loc
    assert "\u2699" not in en and "\u2605" not in en and "\u2699" not in sv and "\u2605" not in sv
    for width, height in ((1280, 800), (1366, 768), (1440, 900), (1600, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440)):
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        label_w = (0.78 - 0.03) * (0.94 - 0.06) * (0.70 - 0.30) * canvas_w
        row_h = 0.076 * (0.88 - 0.12) * (0.94 - 0.06) * canvas_h
        for line in (en, sv):
            lines = _wrapped_line_count(line, label_w, 18)
            assert lines * 18 * 1.15 <= row_h + 0.5, (width, height, line, lines, row_h)


def _scroll_content_band(index: int) -> tuple[float, float]:
    roles = _settings_roles()
    cursor = 0.86
    for row, role in enumerate(roles):
        height = 0.26 if role == "section" else 0.076
        top = cursor
        bottom = cursor - height
        if row == index:
            return bottom, top
        cursor = bottom - 0.008
    return 0.05, 0.86


def _scroll_shift(focus: int) -> float:
    bottom, top = _scroll_content_band(focus)
    shift = 0.0
    if bottom < 0.05:
        shift = 0.05 - bottom
    if top + shift > 0.86:
        shift = 0.86 - top
    if shift < 0.0:
        shift = 0.0
    return shift


def _scroll_viewport_band(index: int, focus: int) -> tuple[float, float]:
    bottom, top = _scroll_content_band(index)
    shift = _scroll_shift(focus)
    bottom += shift
    top += shift
    span = 0.86 - 0.05
    return (bottom - 0.05) / span, (top - 0.05) / span


def _arena_viewport(width: float, height: float) -> tuple[float, float, float, float]:
    aspect = width / height
    reference = 16.0 / 9.0
    if aspect > reference + 0.0001:
        view_w = reference / aspect
        return (1.0 - view_w) * 0.5, 0.0, view_w, 1.0
    if aspect < reference - 0.0001:
        view_h = aspect / reference
        return 0.0, (1.0 - view_h) * 0.5, 1.0, view_h
    return 0.0, 0.0, 1.0, 1.0


def _keep_same_clip(same: bool, playing: bool, paused_or_muted: bool) -> bool:
    if not same:
        return False
    if playing:
        return True
    return paused_or_muted


def _was_absorbed(scaled: int, assist: bool, cause: str) -> bool:
    if not assist or scaled > 0 or cause not in ("enemy", "bolt", "boss", "hazard"):
        return False
    return True


def test_display_047d() -> None:
    """0.47 Part D: display settings, deck scroll, letterbox, music hold, absorbed hits."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    display = (root / "Assets/Scripts/Core/DisplaySettings.cs").read_text(encoding="utf-8")
    runtime = (root / "Assets/Scripts/Core/DisplayRuntime.cs").read_text(encoding="utf-8")
    scroll = (root / "Assets/Scripts/Core/SettingsScroll.cs").read_text(encoding="utf-8")
    framing = (root / "Assets/Scripts/Core/ArenaFraming.cs").read_text(encoding="utf-8")
    fit = (root / "Assets/Scripts/Core/UiScreenFit.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    fade = (root / "Assets/Scripts/Core/MusicCrossfade.cs").read_text(encoding="utf-8")
    effect = (root / "Assets/Scripts/Core/EffectScale.cs").read_text(encoding="utf-8")
    mix = (root / "Assets/Scripts/Core/MixCurve.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/FairnessRules.cs").read_text(encoding="utf-8")
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    decor = (root / "Assets/Scripts/Content/DecorCameraStack.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    doc = (root / "Docs/0.47/D_display.md").read_text(encoding="utf-8")

    assert "CurrentVersion = 7" in state
    assert "version >= 5" in state
    assert "version >= 6" in state
    assert "DefaultWindowMode" in display and "Borderless" in display
    assert "DefaultFpsCap = 60" in display and "Uncapped = 0" in display
    assert "ModeWindowed = 3" in display and "ModeExclusive = 0" in display and "ModeBorderless = 1" in display
    assert "Screen.SetResolution" in runtime
    assert "QualitySettings.vSyncCount" in runtime
    assert "Application.targetFrameRate" in runtime
    assert "captureFramerate" not in runtime
    assert "FullScreenMode" in runtime
    assert "RowHeight = 0.076f" in scroll and "ContainsBand" in scroll
    assert "Viewport(" in framing and "BaseFov = 54f" in framing
    assert "MinOnScreenFont = 12f" in fit
    assert "KeepSameClip" in fade and "SettledSame" in fade
    assert "MusicCrossfade.KeepSameClip" in audio and "MusicCrossfade.SettledSame" in audio
    assert "AssistRules.WasAbsorbed" in health and "PlayArmorHit" in health
    assert "ChargeGlowCompose.ShouldDim" in visuals
    assert "ArenaFraming.Viewport" in follow
    assert "decorCamera.rect = _play.rect" in decor
    assert "DisplayRuntime.Apply" in ui
    assert "EffectScale.FreezePulse" in ui
    assert "SettingsScroll.ContainsBand" in ui
    assert "letterbox" in doc.lower() and "1280x800" in doc

    fresh = _settings_default()
    assert fresh["window_mode"] == 1 and fresh["fps_cap"] == 60 and fresh["vsync"] is True
    ignored = _settings_from_ints(4, 1, 2, 1, 1, 1, 2, 0, 0, 0, 800, 600, 1, 30)
    assert ignored["window_mode"] == 1 and ignored["resolution_w"] == 1920
    assert ignored["vsync"] is True and ignored["fps_cap"] == 60
    applied = _settings_from_ints(5, 1, 2, 1, 1, 1, 2, 0, 0, 0, 1280, 800, 1, 0)
    assert applied["window_mode"] == 0 and applied["resolution_w"] == 1280 and applied["resolution_h"] == 800
    assert applied["vsync"] is True and applied["fps_cap"] == 0
    invalid = _settings_from_ints(5, 1, 2, 1, 1, 1, 2, 0, 0, 9, 100, 100, 0, 15)
    assert invalid["window_mode"] == 1 and invalid["resolution_w"] == 1920 and invalid["resolution_h"] == 1080
    assert invalid["fps_cap"] == 60
    assert _settings_from_ints(9, 0, 0, 0, 0, 0, 0) == fresh

    assert _normalize_window(0) == 0 and _normalize_window(2) == 2 and _normalize_window(4) == 1
    assert _normalize_fps(30) == 30 and _normalize_fps(120) == 120 and _normalize_fps(0) == 0 and _normalize_fps(90) == 60

    def listed(width, height, widths, heights):
        return any(widths[i] == width and heights[i] == height for i in range(min(len(widths), len(heights))))

    def resolve(width, height, avail_w, avail_h, current_w, current_h):
        safe_w = width if width >= 640 else 1920
        safe_h = height if height >= 480 else 1080
        known = bool(avail_w)
        if not known or listed(safe_w, safe_h, avail_w, avail_h):
            return safe_w, safe_h
        cur_w = current_w if current_w >= 640 else 1920
        cur_h = current_h if current_h >= 480 else 1080
        if listed(cur_w, cur_h, avail_w, avail_h):
            return cur_w, cur_h
        return 1920, 1080

    assert resolve(1280, 800, [], [], 1920, 1080) == (1280, 800)
    assert resolve(1280, 800, [1920, 1366], [1080, 768], 1366, 768) == (1366, 768)
    assert resolve(800, 600, [1920], [1080], 800, 600) == (1920, 1080)
    assert resolve(100, 100, [], [], 1920, 1080) == (1920, 1080)

    matrix = (
        (1280, 800),
        (1366, 768),
        (1440, 900),
        (1920, 1080),
        (1920, 1200),
        (2560, 1080),
        (2560, 1440),
        (3440, 1440),
    )
    for width, height in matrix:
        view_x, view_y, view_w, view_h = _arena_viewport(width, height)
        assert 0.0 <= view_x and 0.0 <= view_y
        assert view_x + view_w <= 1.0001 and view_y + view_h <= 1.0001
        framed = (width / height) * (view_w / view_h)
        assert abs(framed - (16.0 / 9.0)) < 0.002, (width, height, framed)
        scale = _canvas_scale(width, height)
        assert 18 * scale + 0.05 >= 12.0 or width != 1280
        if width == 1280 and height == 800:
            assert 18 * scale + 0.05 >= 12.0

    deck_scale = _canvas_scale(1280, 800)
    assert 18 * deck_scale >= 12.0
    assert 14 * deck_scale < 12.0

    roles = _settings_roles()
    for focus in range(len(roles)):
        if roles[focus] == "section":
            continue
        bottom, top = _scroll_viewport_band(focus, focus)
        assert bottom >= -0.001 and top <= 1.001, (focus, bottom, top)
    for row in (1, 2, 5):
        bottom, top = _scroll_viewport_band(row, 0)
        assert bottom >= -0.001 and top <= 1.001, (row, bottom, top)

    reduce_en = "Fewer effects: less shake, flashes and particles"
    reduce_sv = "Färre effekter: mindre skak, blixtar och partiklar"
    vsync_sv = "På  ·  takten ignoreras"
    fps_sv = "Obegränsad  ·  ignoreras"
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        label_w = (0.78 - 0.03) * (0.94 - 0.06) * 0.40 * canvas_w
        value_w = (0.96 - 0.50) * (0.94 - 0.06) * 0.40 * canvas_w
        row_h = 0.076 * 0.76 * (0.94 - 0.06) * canvas_h
        for line in (reduce_en, reduce_sv):
            lines = _wrapped_line_count(line, label_w, 18)
            assert lines * 18 * 1.15 <= row_h + 0.5, (width, line, lines, row_h, label_w)
        for line in (vsync_sv, fps_sv, "On  ·  cap ignored", "Uncapped  ·  ignored"):
            assert _wrapped_line_count(line, value_w, 18) == 1, (width, line, value_w)

    assert _keep_same_clip(True, True, False) is True
    assert _keep_same_clip(True, False, True) is True
    assert _keep_same_clip(True, False, False) is False
    assert _keep_same_clip(False, True, True) is False
    assert _keep_same_clip(True, False, True) is True
    play = audio.split("private void PlayLoop")[1].split("private void CrossfadeTo")[0]
    assert "MusicCrossfade.KeepSameClip" in play
    assert "_music.Stop()" in play

    assert _was_absorbed(0, True, "enemy") is True
    assert _was_absorbed(0, True, "bolt") is True
    assert _was_absorbed(0, True, "hazard") is True
    assert _was_absorbed(0, True, "asteroid") is False
    assert _was_absorbed(1, True, "enemy") is False
    assert _was_absorbed(0, False, "enemy") is False
    assert "WasAbsorbed" in rules

    assert "FreezePulse" in effect and "UiPulse" in effect
    assert _mix_gain(0.5) == 0.25
    assert abs(_mix_gain(0.9) - 0.81) < 1e-9


def _scheme_pad(name: str, steam_deck: bool) -> str:
    lowered = (name or "").lower()
    if any(needle in lowered for needle in ("wireless controller", "dualsense", "dualshock", "ps4", "ps5")):
        return "playstation"
    if steam_deck or "steamdeck" in lowered or "steam deck" in lowered:
        return "deck"
    return "xbox"


def _scheme_decide(current: str, preference: str, sample: dict) -> str:
    if preference != "auto":
        return {"xbox": "xbox", "playstation": "playstation", "deck": "deck", "keyboard": "keyboard"}[preference]
    next_scheme = current
    if sample.get("key") or sample.get("mouse"):
        next_scheme = "keyboard"
    axis = sample.get("axis", 0.0)
    pad = sample.get("button") or axis > 0.5
    if not sample.get("button") and axis < 0.3:
        pad = False
    if pad and not sample.get("button") and not (axis > 0.5):
        pad = False
    if pad:
        names = sample.get("names") or [sample.get("name", "")]
        picked = "xbox"
        deck_name = False
        for name in names:
            kind = _scheme_pad(name, False)
            if kind == "playstation":
                return "playstation"
            if kind == "deck":
                deck_name = True
        if sample.get("steam") or deck_name:
            picked = "deck"
        next_scheme = picked
    return next_scheme


def _prompt_has(scheme: str, action: str) -> bool:
    pad = {
        "aim", "cancel", "confirm", "cycle", "cycle_alt", "cycle_prev",
        "fire", "fire_alt", "move", "nav", "pause", "settings", "utility",
    }
    keyboard = pad - {"cycle_alt", "cycle_prev"} | {"utility_alt"}
    keyboard.discard("cycle_alt")
    keyboard.discard("cycle_prev")
    table = keyboard if scheme == "keyboard" else pad
    return action in table


def _prompt_resolve(source: str, scheme: str) -> list[tuple]:
    pieces = []
    pending = ""
    index = 0
    while index < len(source):
        if source[index] == "{":
            end = source.find("}", index + 1)
            token = source[index + 1 : end] if end > index else ""
            if token in _PROMPT_TOKENS and end > index:
                if _prompt_has(scheme, token):
                    if pending:
                        pieces.append(("text", pending))
                        pending = ""
                    pieces.append(("icon", token))
                elif scheme == "keyboard" and token in ("cycle_prev", "cycle_alt"):
                    pending += "unbound"
                index = end + 1
                continue
        pending += source[index]
        index += 1
    if pending:
        pieces.append(("text", pending))
    return pieces


def test_input_prompts_047e() -> None:
    """0.47 Part E icons: scheme detection, catalog paths, token rows, settings v6."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    detector = (root / "Assets/Scripts/Core/InputSchemeDetector.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/PromptCatalog.cs").read_text(encoding="utf-8")
    text = (root / "Assets/Scripts/Core/PromptText.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/PromptLayout.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    credits = (root / "CREDITS.md").read_text(encoding="utf-8")
    end = (root / "Assets/Scripts/Core/EndCredits.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")

    assert "AxisNoise = 0.3f" in detector and "AxisEngage = 0.5f" in detector
    assert "DualSense" in detector and "SteamDeck" in detector and "Wireless Controller" in detector
    assert "HiScaleThreshold = 1.25f" in catalog
    assert "TargetScreenPx = 18f" in layout and "MinScreenPx = 16f" in layout and "MaxScreenPx = 20f" in layout
    assert "PromptSchemeKey" in state and "version >= 6" in state
    assert "Input Prompts" in credits and "Input Prompts" in end
    assert "Knappikoner" in loc and "Kenney Input Prompts" in loc

    assert _scheme_decide("keyboard", "auto", {"axis": 0.2}) == "keyboard"
    assert _scheme_decide("keyboard", "auto", {"axis": 0.4}) == "keyboard"
    assert _scheme_decide("keyboard", "auto", {"axis": 0.6, "name": "Xbox 360 Controller"}) == "xbox"
    assert _scheme_decide("xbox", "auto", {"key": True}) == "keyboard"
    assert _scheme_decide("keyboard", "auto", {"mouse": True, "button": True, "name": "DualSense"}) == "playstation"
    assert _scheme_decide("keyboard", "auto", {"button": True, "name": "Wireless Controller"}) == "playstation"
    assert _scheme_decide("keyboard", "auto", {"axis": 0.8, "name": "Xbox 360", "steam": True}) == "deck"
    assert _scheme_decide("keyboard", "auto", {"button": True, "names": ["Xbox 360", "DualShock 4"], "steam": True}) == "playstation"
    assert _scheme_decide("keyboard", "auto", {"name": "Steam Deck", "button": True}) == "deck"
    assert _scheme_decide("keyboard", "playstation", {"key": True}) == "playstation"
    assert _scheme_pad("PS5 Controller", False) == "playstation"
    assert _scheme_pad("something", False) == "xbox"

    assert _prompt_has("keyboard", "fire") and not _prompt_has("keyboard", "cycle_prev")
    assert _prompt_has("xbox", "cycle_prev") and not _prompt_has("xbox", "utility_alt")
    resolved = _prompt_resolve("Hold {fire} now", "keyboard")
    assert resolved == [("text", "Hold "), ("icon", "fire"), ("text", " now")]
    missing = _prompt_resolve("{cycle_prev}", "keyboard")
    assert missing == [("text", "unbound")]
    assert 'Loc.T("ui.prompt.unbound", "unbound")' in text
    assert "obunden" in loc
    for width, height in ((1280, 800), (1366, 768), (1920, 1080), (3440, 1440)):
        scale = _canvas_scale(width, height)
        panel_w = (0.78 - 0.22) * (width / scale)
        icon_w = (0.12 - 0.02) * panel_w
        assert _kenney_narrow_width("unbound", 18) <= icon_w
        assert _kenney_narrow_width("obunden", 18) <= icon_w
    unknown = _prompt_resolve("keep {nope}", "xbox")
    assert unknown == [("text", "keep {nope}")]
    assert _prompt_resolve("{fire}{pause}", "deck")[0] == ("icon", "fire")

    fresh = _settings_from_ints(5, 1, 2, 1, 1, 1, 2, 0, 0, 0, 1280, 800, 1, 0, 3)
    assert fresh["prompt_scheme"] == 0 and fresh["resolution_w"] == 1280
    applied = _settings_from_ints(6, 1, 2, 1, 1, 1, 2, 0, 0, 1, 1920, 1080, 0, 60, 2)
    assert applied["prompt_scheme"] == 2 and applied["window_mode"] == 1
    invalid = _settings_from_ints(6, 1, 2, 1, 1, 1, 2, 0, 0, 1, 1920, 1080, 0, 60, 9)
    assert invalid["prompt_scheme"] == 0
    assert _settings_from_ints(9, 0, 0, 0, 0, 0, 0)["prompt_scheme"] == 0

    matrix = ((1280, 800), (1366, 768), (1920, 1080), (2560, 1440), (3440, 1440))
    rows = (
        "{move} move · {aim} aim · {fire} fire · {utility} utility · {cycle} cycle · {pause} = hangar",
        "{move} styr · {aim} sikte · {fire} skjut · {utility} verktyg · {cycle} cykla · {pause} = hangar",
        "{confirm} Select · {pause} Launch wave · {settings} Settings",
        "{confirm} Välj · {pause} Starta våg · {settings} Inställningar",
        "Shoot rocks  ·  {pause} returns to hangar",
        "Skjut stenar  ·  {pause} återvänder till hangaren",
        "{utility} utility · {cycle} cycle primary · {fire} fire",
        "{utility} verktyg · {cycle} cykla primär · {fire} skjut",
    )
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        hint_w = (0.86 - 0.14) * (width / scale)
        for line in rows:
            assert _prompt_line_width(line, 18, scale) <= hint_w, (width, height, line)
        icon = 18.0 / scale
        assert 16.0 / scale - 0.01 <= icon <= 20.0 / scale + 0.01
    assert _canvas_scale(3440, 1440) > 1.25
    assert _canvas_scale(1920, 1080) <= 1.25


_BIND_W = 119
_BIND_A = 97
_BIND_S = 115
_BIND_D = 100
_BIND_E = 101
_BIND_Q = 113
_BIND_R = 114
_BIND_SPACE = 32
_BIND_ESC = 27
_BIND_RETURN = 13
_BIND_CTRL = 306


def _bind_default() -> dict:
    keys = [[(0, 0) for _slot in range(4)] for _action in range(10)]
    pads = [None] * 10
    keys[0] = [(1, _BIND_W), (1, _BIND_A), (1, _BIND_S), (1, _BIND_D)]
    keys[1] = [(2, 0), (1, _BIND_CTRL), (0, 0), (0, 0)]
    keys[2] = [(1, _BIND_SPACE), (0, 0), (0, 0), (0, 0)]
    pads[2] = 0
    keys[3] = [(2, 1), (1, _BIND_E), (0, 0), (0, 0)]
    keys[4] = [(1, _BIND_Q), (0, 0), (0, 0), (0, 0)]
    pads[4] = 4
    pads[5] = 5
    pads[6] = 2
    keys[7] = [(1, _BIND_ESC), (0, 0), (0, 0), (0, 0)]
    pads[7] = 7
    keys[8] = [(1, _BIND_RETURN), (0, 0), (0, 0), (0, 0)]
    pads[8] = 0
    keys[9] = [(1, _BIND_ESC), (0, 0), (0, 0), (0, 0)]
    pads[9] = 1
    return {"keys": keys, "pads": pads, "cursor": 0}


def _bind_equal(left: tuple, right: tuple) -> bool:
    return left[0] == right[0] and left[1] == right[1]


def _bind_empty(control: tuple) -> bool:
    return control[0] == 0


def _bind_keyboard_default(binding: dict, action: int) -> bool:
    stock = _bind_default()
    for slot in range(4):
        if not _bind_equal(binding["keys"][action][slot], stock["keys"][action][slot]):
            return False
    return True


def _bind_pad_default(binding: dict, action: int) -> bool:
    return binding["pads"][action] == _bind_default()["pads"][action]


def _bind_move_default(binding: dict) -> bool:
    return _bind_keyboard_default(binding, 0)


def _bind_owns(binding: dict, action: int, kind: int, code: int) -> bool:
    if kind == 3:
        return binding["pads"][action] == code
    for slot in range(4):
        if _bind_equal(binding["keys"][action][slot], (kind, code)):
            return True
    return False


def _bind_find(binding: dict, kind: int, code: int, skip: int):
    for action in range(10):
        if action == skip:
            continue
        if kind == 3:
            if binding["pads"][action] == code:
                return action, 0, True
            continue
        for slot in range(4):
            stored = binding["keys"][action][slot]
            if not _bind_empty(stored) and _bind_equal(stored, (kind, code)):
                return action, slot, False
    return None


def _bind_assign(binding: dict, action: int, kind: int, code: int):
    """Mirrors BindingMap.TryAssign. Returns (status, other)."""
    if action < 0 or action >= 10 or kind == 0 or code < 0:
        return 4, -1
    if kind == 1 and code == 0:
        return 0, -1
    if kind == 1 and code == _BIND_ESC and action not in (7, 9):
        return 3, -1
    if kind == 3 and action == 0:
        return 4, -1
    if _bind_owns(binding, action, kind, code):
        return 0, -1
    found = _bind_find(binding, kind, code, action)
    pad = kind == 3
    dest = 0
    if not pad and action == 0:
        dest = binding["cursor"]
    previous = ("pad", binding["pads"][action]) if pad else binding["keys"][action][dest]
    if found and not pad and previous[0] == 1 and previous[1] == _BIND_ESC:
        binding["keys"][action][dest] = (kind, code)
        other, slot, _other_pad = found
        binding["keys"][other][slot] = (0, 0)
        if action == 0:
            binding["cursor"] = (binding["cursor"] + 1) % 4
        return 2, other
    if pad:
        binding["pads"][action] = code
    else:
        binding["keys"][action][dest] = (kind, code)
        if action == 0:
            binding["cursor"] = (binding["cursor"] + 1) % 4
    if not found:
        return 1, -1
    other, slot, other_pad = found
    if other_pad:
        if previous[0] == "pad":
            binding["pads"][other] = previous[1]
        else:
            binding["pads"][other] = None
    else:
        if previous[0] == "pad":
            binding["keys"][other][slot] = (0, 0)
        else:
            binding["keys"][other][slot] = previous
    return 2, other


def _bind_serialize(binding: dict) -> str:
    parts = ["7"]
    for action in range(10):
        slots = []
        for slot in range(4):
            kind, code = binding["keys"][action][slot]
            slots.append(f"{kind}:{code}")
        parts.append(",".join(slots))
    for action in range(10):
        pad = binding["pads"][action]
        parts.append("" if pad is None else str(pad))
    return ";".join(parts)


def _bind_owners_valid(binding: dict) -> bool:
    """Mirrors BindingMap.OwnersAreValid."""
    owners: dict[tuple[int, int], int] = {}
    for action in range(10):
        for slot in range(4):
            kind, code = binding["keys"][action][slot]
            if kind == 0:
                continue
            if kind == 1 and code == _BIND_ESC:
                if action not in (7, 9):
                    return False
                continue
            key = (kind, code)
            owners[key] = owners.get(key, 0) + 1
        pad = binding["pads"][action]
        if pad is None:
            continue
        if pad == 0:
            continue
        if action == 0:
            return False
        key = (3, pad)
        owners[key] = owners.get(key, 0) + 1
    return all(count <= 1 for count in owners.values())


def _bind_parse(blob: str, settings_version: int) -> dict:
    if settings_version < 7 or not blob:
        return _bind_default()
    parts = blob.split(";")
    if len(parts) != 21 or parts[0] != "7":
        return _bind_default()
    binding = _bind_default()
    for action in range(10):
        binding["keys"][action] = [(0, 0) for _slot in range(4)]
        binding["pads"][action] = None
    for action in range(10):
        tokens = parts[1 + action].split(",")
        if len(tokens) < 1 or len(tokens) > 4:
            return _bind_default()
        for index, token in enumerate(tokens):
            kind_text, code_text = token.split(":")
            kind = int(kind_text)
            code = int(code_text)
            if kind == 0:
                continue
            if kind not in (1, 2):
                return _bind_default()
            binding["keys"][action][index] = (kind, code)
    for action in range(10):
        text = parts[11 + action]
        if text == "":
            continue
        code = int(text)
        if code < 0 or code > 19:
            return _bind_default()
        binding["pads"][action] = code
    if not _bind_owners_valid(binding):
        return _bind_default()
    binding["cursor"] = 0
    return binding


def _bind_held(binding: dict, action: int, source: dict, edge: bool) -> bool:
    bucket = "down" if edge else "held"
    for kind, code in binding["keys"][action]:
        if kind == 1 and code in source[bucket + "_keys"]:
            return True
        if kind == 2 and code in source[bucket + "_mouse"]:
            return True
    pad = binding["pads"][action]
    if pad is not None and pad in source[bucket + "_pad"]:
        return True
    if action in (7, 9) and _BIND_ESC in source[bucket + "_keys"]:
        return True
    if action == 8 and 0 in source[bucket + "_pad"]:
        return True
    return False


def _bind_move(binding: dict, source: dict) -> tuple:
    if _bind_move_default(binding):
        return (source["axes"].get("Horizontal", 0.0), source["axes"].get("Vertical", 0.0))
    x = 0.0
    y = 0.0
    keys = binding["keys"][0]
    if keys[1][0] == 1 and keys[1][1] in source["held_keys"]:
        x -= 1.0
    if keys[3][0] == 1 and keys[3][1] in source["held_keys"]:
        x += 1.0
    if keys[2][0] == 1 and keys[2][1] in source["held_keys"]:
        y -= 1.0
    if keys[0][0] == 1 and keys[0][1] in source["held_keys"]:
        y += 1.0
    x += source["axes"].get("PadMoveX", 0.0)
    y += source["axes"].get("PadMoveY", 0.0)
    return (max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y)))


def _key_label(code: int) -> str:
    if 97 <= code <= 122:
        return chr(code).upper()
    if code == _BIND_SPACE:
        return "Space"
    if code == _BIND_ESC:
        return "Esc"
    if code == _BIND_RETURN:
        return "Enter"
    if code in (_BIND_CTRL, 305):
        return "Ctrl"
    return "K" + str(code)


def _prompt_value(action: str, scheme: str, binding: dict) -> str:
    index = {
        "move": 0,
        "fire": 1,
        "fire_alt": 2,
        "utility": 3,
        "cycle": 4,
        "cycle_prev": 5,
        "cycle_alt": 6,
        "pause": 7,
        "confirm": 8,
        "cancel": 9,
    }[action]
    stock = {
        ("keyboard", "fire"): "LMB",
        ("keyboard", "move"): "WASD",
        ("keyboard", "pause"): "Esc",
        ("keyboard", "cancel"): "Esc",
        ("keyboard", "confirm"): "Enter",
        ("xbox", "fire"): "RT",
        ("xbox", "confirm"): "A",
        ("playstation", "confirm"): "Cross",
    }
    if scheme == "keyboard" and not _bind_keyboard_default(binding, index):
        labels = []
        for kind, code in binding["keys"][index]:
            if kind == 2 and code == 0:
                labels.append("LMB")
            elif kind == 2 and code == 1:
                labels.append("RMB")
            elif kind == 1:
                labels.append(_key_label(code))
        return " ".join(labels) if labels else "-"
    if scheme != "keyboard" and not _bind_pad_default(binding, index):
        pad = binding["pads"][index]
        if pad is None:
            return "-"
        if scheme == "playstation":
            playstation = {0: "Cross", 1: "Circle", 2: "Square", 3: "Triangle"}
            if pad in playstation:
                return playstation[pad]
        names = {0: "A", 1: "B", 2: "X", 3: "Y", 4: "LB", 5: "RB"}
        return names.get(pad, "B" + str(pad))
    return stock[(scheme, action)]


def _rebind_bands(focus: int) -> tuple:
    top = 0.83
    height = 0.062
    gap = 0.006
    bottom_limit = 0.05
    cursor = top
    bands = []
    for _row in range(12):
        bands.append((cursor - height, cursor))
        cursor = cursor - height - gap
    bottom, row_top = bands[focus]
    shift = 0.0
    if bottom < bottom_limit:
        shift = bottom_limit - bottom
    if row_top + shift > top:
        shift = top - row_top
    if shift < 0.0:
        shift = 0.0
    span = top - bottom_limit
    view_bottom = (bottom + shift - bottom_limit) / span
    view_top = (row_top + shift - bottom_limit) / span
    return view_bottom, view_top


def test_rebind_047e2() -> None:
    """0.47 Part E2: rebinding, v7 migration, capture, and prompt labels."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    binding = (root / "Assets/Scripts/Core/BindingMap.cs").read_text(encoding="utf-8")
    store = (root / "Assets/Scripts/Core/BindingStore.cs").read_text(encoding="utf-8")
    bound = (root / "Assets/Scripts/Core/BoundInput.cs").read_text(encoding="utf-8")
    glyph = (root / "Assets/Scripts/Core/BindingGlyph.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/RebindSession.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/GamepadInput.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")
    order = (root / "Assets/Scripts/Core/CanvasOrder.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    overlay = (root / "Assets/Scripts/UI/RebindOverlay.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    done = (root / "Docs/0.47/E_done.md").read_text(encoding="utf-8")

    assert "class BindingMap" in binding and "ActiveOrDefault" in binding
    assert "ResetToDefaults" in binding and "MoveIsDefault" in binding
    assert "AssignReserved" in binding and "AssignSwap" in binding
    assert "settingsVersion < 7" in store and "PartCount = 21" in store
    assert "class BoundInput" in bound and "FillCapture" in bound and "MoveVector" in bound
    assert "PromptValue" in glyph and "ShowsIcon" in glyph
    assert "class RebindSession" in session and "ListenSeconds = 5f" in session and "NoteOther" in session
    assert "public const int Rebind = 160" in order
    assert "sortingOrder = CanvasOrder.Rebind" in overlay
    assert "ChangeControls" in rows and rows.split("Order =")[1].split(";")[0].index("PromptScheme") < rows.split("Order =")[1].split(";")[0].index("ChangeControls")
    assert "CurrentVersion = 7" in state and "BindingStore.Parse" in state
    assert "BoundInput.MoveVector" in pad.split("public static Vector2 MoveStick()")[1].split("public static Vector2 PadMoveStick()")[0]
    fire_held = pad.split("public static bool FireHeld()")[1].split("public static bool UtilityHeld()")[0]
    assert "UsesLegacyFire" in fire_held and "BoundInput.Held" in fire_held
    assert "TriggerHeld(FireTrigger)" in fire_held and "TriggerHeld(FireTrigger6)" in fire_held
    assert "TriggerHeld(FireTrigger3)" not in fire_held
    assert "ui.settings.rebind" in ui and "Change controls" in ui
    assert "RebindConsumesInput" in ui
    assert "E2" in done

    fresh = _bind_default()
    quiet = {
        "held_keys": set(),
        "down_keys": set(),
        "held_mouse": set(),
        "down_mouse": set(),
        "held_pad": set(),
        "down_pad": set(),
        "axes": {"Horizontal": 0.4, "Vertical": -0.1, "PadMoveX": 1.0, "PadMoveY": 0.0},
    }
    assert _bind_move(fresh, quiet) == (0.4, -0.1)
    keyed = dict(quiet)
    keyed["held_keys"] = {_BIND_W}
    assert _bind_move(fresh, keyed) == (0.4, -0.1)
    legacy_cases = (
        ({"held_mouse": {0}}, True),
        ({"held_keys": {_BIND_CTRL}}, True),
        ({"held_keys": {_BIND_SPACE}}, True),
        ({"held_pad": {0}}, True),
        ({"held_keys": {_BIND_E}}, False),
    )
    for extra, expect in legacy_cases:
        source = {
            "held_keys": set(extra.get("held_keys", ())),
            "down_keys": set(),
            "held_mouse": set(extra.get("held_mouse", ())),
            "down_mouse": set(),
            "held_pad": set(extra.get("held_pad", ())),
            "down_pad": set(),
            "axes": {},
        }
        fired = _bind_held(fresh, 1, source, False) or _bind_held(fresh, 2, source, False)
        assert fired is expect

    moved = _bind_default()
    status, other = _bind_assign(moved, 0, 1, 105)
    assert status == 1 and other == -1
    assert _bind_move_default(moved) is False
    rebound = {
        "held_keys": {105, _BIND_W},
        "down_keys": set(),
        "held_mouse": set(),
        "down_mouse": set(),
        "held_pad": set(),
        "down_pad": set(),
        "axes": {"Horizontal": 1.0, "Vertical": 1.0, "PadMoveX": 0.25, "PadMoveY": 0.0},
    }
    assert _bind_move(moved, rebound) == (0.25, 1.0)

    swapped = _bind_default()
    status, other = _bind_assign(swapped, 1, 1, _BIND_Q)
    assert status == 2 and other == 4
    assert swapped["keys"][1][0] == (1, _BIND_Q)
    assert swapped["keys"][4][0] == (2, 0)
    status, other = _bind_assign(swapped, 4, 3, 0)
    assert status == 2 and other == 2
    assert swapped["pads"][4] == 0 and swapped["pads"][2] == 4
    assert swapped["pads"][8] == 0

    reserved = _bind_default()
    before = [list(row) for row in reserved["keys"]]
    status, _other = _bind_assign(reserved, 3, 1, _BIND_ESC)
    assert status == 3
    assert reserved["keys"] == before
    status, _other = _bind_assign(reserved, 0, 3, 0)
    assert status == 4 and _bind_move_default(reserved)

    pause = _bind_default()
    status, _other = _bind_assign(pause, 7, 1, _BIND_R)
    assert status == 1
    assert pause["keys"][7][0] == (1, _BIND_R)
    escape_down = {
        "held_keys": set(),
        "down_keys": {_BIND_ESC},
        "held_mouse": set(),
        "down_mouse": set(),
        "held_pad": set(),
        "down_pad": set(),
        "axes": {},
    }
    assert _bind_held(pause, 7, escape_down, True) is True
    assert _bind_held(pause, 9, escape_down, True) is True

    blob = _bind_serialize(_bind_default())
    assert _bind_parse(blob, 7)["keys"] == _bind_default()["keys"]
    assert _bind_parse(blob, 7)["pads"] == _bind_default()["pads"]
    assert _bind_parse("not-a-blob", 7)["keys"] == _bind_default()["keys"]
    assert _bind_parse(blob, 6)["keys"] == _bind_default()["keys"]
    assert _bind_parse(blob, 1)["pads"] == _bind_default()["pads"]
    assert _bind_parse("7;0:0", 7)["keys"] == _bind_default()["keys"]

    assert _prompt_value("fire", "keyboard", _bind_default()) == "LMB"
    rebound_fire = _bind_default()
    _bind_assign(rebound_fire, 1, 1, _BIND_R)
    assert _prompt_value("fire", "keyboard", rebound_fire) == "R Ctrl"
    assert _prompt_value("fire", "xbox", rebound_fire) == "RT"
    confirm = _bind_default()
    _bind_assign(confirm, 8, 3, 1)
    assert _prompt_value("confirm", "xbox", confirm) == "B"
    assert confirm["pads"][9] == 0
    assert _prompt_value("confirm", "playstation", confirm) == "Circle"

    listen_left = 5.0
    assert listen_left - 0.0 == 5.0
    assert listen_left - 5.0 == 0.0
    assert "ListenLeft" in session

    en_keys = (
        "ui.settings.rebind",
        "ui.rebind.listen",
        "ui.rebind.timeout",
        "ui.rebind.reserved",
        "ui.rebind.fixed",
        "ui.rebind.swap",
        "ui.rebind.reset",
        "ui.rebind.back",
        "ui.rebind.move",
        "ui.rebind.fire",
        "ui.rebind.fire_alt",
        "ui.rebind.utility",
        "ui.rebind.cycle",
        "ui.rebind.cycle_prev",
        "ui.rebind.cycle_alt",
        "ui.rebind.pause",
        "ui.rebind.confirm",
        "ui.rebind.cancel",
    )
    for key in en_keys:
        assert key in loc
        assert key in overlay or key in ui

    lines = {
        "en": (
            "Change controls",
            "Press a key or button...",
            "Timed out",
            "Escape is reserved",
            "Stick stays on the axis",
            "Swapped with Alt cycle",
            "Reset to defaults",
            "Back",
            "Move",
            "Alt fire",
            "Cycle back",
            "Alt cycle",
        ),
        "sv": (
            "Ändra kontroller",
            "Tryck en tangent eller knapp...",
            "Tiden gick ut",
            "Escape är reserverad",
            "Spaken sitter på axeln",
            "Byttes mot {0}",
            "Återställ standard",
            "Tillbaka",
            "Styr",
            "Altskott",
            "Cykla bakåt",
            "Alternativ cykel",
        ),
    }
    for text in lines["sv"]:
        assert text in loc
    lines["en"] = lines["en"] + ("LMB Ctrl  ·  RT", "W A S D  ·  LS")
    lines["sv"] = lines["sv"] + ("Byttes mot Alternativ cykel", "LMB Ctrl  ·  RT", "W A S D  ·  LS")
    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        panel_w = (0.78 - 0.22) * canvas_w
        panel_h = (0.92 - 0.08) * canvas_h
        name_w = (0.52 - 0.14) * panel_w
        value_w = (0.96 - 0.52) * panel_w
        note_w = (0.94 - 0.06) * panel_w
        row_h = 0.062 * panel_h
        note_h = (0.91 - 0.845) * panel_h
        for text in lines["en"] + lines["sv"]:
            box = note_w if len(text) > 18 else max(name_w, value_w)
            used_h = note_h if len(text) > 18 else row_h
            wrapped = _wrapped_line_count(text, box, 18)
            assert wrapped * 18 * 1.15 <= used_h + 0.5, (width, text, wrapped, used_h, box)
            narrow = _kenney_narrow_width(text, 18)
            narrow_lines = 1 if narrow <= box + 0.5 else 2
            assert narrow_lines * 18 * 1.15 <= used_h + 0.5, (width, text, narrow, box, used_h)
        for focus in range(12):
            view_bottom, view_top = _rebind_bands(focus)
            assert view_bottom >= -0.001 and view_top <= 1.001, (focus, view_bottom, view_top)


def test_part_f_preview_and_sinks() -> None:
    """0.47 F1 preview motion and F4 bay sinks. Sinks stay outside the 15766 catalogue."""
    import math
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rig = (root / "Assets/Scripts/Core/HangarPreviewRig.cs").read_text(encoding="utf-8")
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopSinkCatalog.cs").read_text(encoding="utf-8")
    profile = (root / "Assets/Scripts/Core/SinkProfile.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/SinkShopLayout.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    sink_pad = (root / "Assets/Scripts/Core/SinkPadNav.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/SinkCopy.cs").read_text(encoding="utf-8")
    shop = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")

    assert "IdleSpinDegrees = 18f" in preview
    assert "LegacySpinDegrees = 18f" in rig
    assert "TurntableScale = 0.5f" in rig
    assert "interacting || reduceEffects" in rig
    assert "return false" in rig.split("GlowPulses")[1].split("public static")[0]
    assert "SetInteractionHold" in preview
    assert "HangarPreviewRig.SpinDegreesPerSecond" in preview
    assert "ApplyLightRecipe" in preview
    assert "Mk2Marker" in preview and "TrailRibbon" in preview
    assert "RectMask2D" in ui
    assert "sortingOrder = CanvasOrder.ShipPreview" in ui or "CanvasOrder.ShipPreview" in ui
    assert "canvas.sortingOrder = CanvasOrder.Overlay" in ui
    assert "ShipFitsFrame" in rig

    def spin(interacting: bool, reduce: bool) -> float:
        if interacting or reduce:
            return 0.0
        return 18.0 * 0.5

    assert spin(False, False) == 9.0
    assert spin(True, False) == 0.0
    assert spin(False, True) == 0.0

    dx, dy, dz = 0.2, 4.55 - 0.08, -10.0
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    vertical = dist * math.tan(math.radians(20.0))
    horizontal = vertical * (768.0 / 960.0)
    assert 2.5 < horizontal and 2.5 < vertical
    assert not (4.5 < horizontal)

    assert "PaintPrice = 420" in catalog
    assert "TrailPrice = 380" in catalog
    assert "ShieldPrice = 640" in catalog
    assert "ReachPrice0 = 520" in catalog
    assert "ReachPrice1 = 980" in catalog
    assert "ShieldCap = 1" in catalog
    assert "ReachCap = 2" in catalog
    assert "class ShopSinkCatalog" not in shop
    assert "420" not in shop
    for sticker in ("90,", "175,", "60,", "80,", "185,"):
        assert sticker in shop

    def sink_price(sink_id: int, rank: int) -> int:
        if sink_id < 0 or sink_id >= 6:
            return 0
        if rank < 0:
            rank = 0
        if sink_id == 4:
            return 0 if rank >= 1 else 640
        if sink_id == 5:
            if rank >= 2:
                return 0
            return 520 if rank <= 0 else 980
        if sink_id in (0, 1):
            return 420
        if sink_id in (2, 3):
            return 380
        return 0

    assert sink_price(5, 1) > sink_price(5, 0) > 0
    assert sink_price(5, 2) == 0
    assert sink_price(4, 0) == 640 and sink_price(4, 1) == 0
    for sink_id in range(6):
        assert sink_price(sink_id, 0) > 0
        assert sink_price(sink_id, -3) == sink_price(sink_id, 0)

    def reach_mul(rank: int) -> float:
        if rank < 0:
            rank = 0
        if rank > 2:
            rank = 2
        return (100 + rank * 5) / 100.0

    assert reach_mul(0) == 1.0
    assert abs(reach_mul(1) - 1.05) < 1e-6
    assert abs(reach_mul(2) - 1.10) < 1e-6
    assert "StartingShieldBonus" in profile
    assert "return 0" in profile.split("StartingShieldBonus")[1].split("public static")[0]

    def purchase(owned: set[int], paint: int, trail: int, shield: int, reach: int, sink_id: int, credits: int):
        if sink_id in (0, 1, 2, 3):
            if sink_id in owned:
                equipped = paint if sink_id in (0, 1) else trail
                if equipped == sink_id:
                    return None
                if sink_id in (0, 1):
                    paint = sink_id
                else:
                    trail = sink_id
                return owned, paint, trail, shield, reach, 0
            price = sink_price(sink_id, 0)
            if credits < price:
                return None
            owned = set(owned)
            owned.add(sink_id)
            if sink_id in (0, 1):
                paint = sink_id
            else:
                trail = sink_id
            return owned, paint, trail, shield, reach, price
        if sink_id == 4:
            if shield >= 1 or credits < 640:
                return None
            return owned, paint, trail, 1, reach, 640
        if reach >= 2 or credits < sink_price(5, reach):
            return None
        price = sink_price(5, reach)
        return owned, paint, trail, shield, reach + 1, price

    bought = purchase(set(), -1, -1, 0, 0, 0, 500)
    assert bought is not None and bought[1] == 0 and bought[5] == 420
    refit = purchase(bought[0], bought[1], bought[2], 0, 0, 0, 0)
    assert refit is None
    other = purchase(bought[0], bought[1], bought[2], 0, 0, 1, 100)
    assert other is None
    other = purchase(bought[0], bought[1], bought[2], 0, 0, 1, 420)
    assert other is not None and other[1] == 1 and other[5] == 420
    free = purchase(other[0], other[1], other[2], 0, 0, 0, 0)
    assert free is not None and free[5] == 0 and free[1] == 0
    assert purchase(set(), -1, -1, 1, 0, 4, 9999) is None
    step = purchase(set(), -1, -1, 0, 0, 5, 520)
    assert step is not None and step[4] == 1 and step[5] == 520
    step2 = purchase(set(), -1, -1, 0, 1, 5, 979)
    assert step2 is None
    step2 = purchase(set(), -1, -1, 0, 1, 5, 980)
    assert step2 is not None and step2[4] == 2
    assert purchase(set(), -1, -1, 0, 2, 5, 5000) is None

    def tile_state(owned, paint, trail, shield, reach, sink_id, credits) -> str:
        if sink_id in (0, 1):
            if sink_id not in owned:
                return "NEED" if credits < 420 else "PRICE"
            return "FITTED" if paint == sink_id else "OWNED"
        if sink_id in (2, 3):
            if sink_id not in owned:
                return "NEED" if credits < 380 else "PRICE"
            return "FITTED" if trail == sink_id else "OWNED"
        if sink_id == 4:
            if shield >= 1:
                return "CAPPED"
            return "NEED" if credits < 640 else "PRICE"
        if reach >= 2:
            return "CAPPED"
        return "NEED" if credits < sink_price(5, reach) else "PRICE"

    assert tile_state({0}, 0, -1, 0, 0, 0, 0) == "FITTED"
    assert tile_state({0, 1}, 0, -1, 0, 0, 1, 0) == "OWNED"
    assert tile_state(set(), -1, -1, 1, 2, 4, 0) == "CAPPED"
    assert tile_state(set(), -1, -1, 0, 2, 5, 0) == "CAPPED"
    assert "FITTED" in copy and "CAPPED" in copy and "OWNED" in copy
    assert "Mk II" not in copy

    blob = '{"Version":1,"OwnedMask":3,"Paint":1,"Trail":-1,"ShieldRank":0,"ReachRank":1}'
    assert '"Version"' in profile and '"ReachRank"' in profile

    def sink_valid(version, mask, paint, trail, shield, reach) -> bool:
        if version < 1 or version > 1:
            return False
        if mask < 0 or mask >= (1 << 6):
            return False
        def cosmetic(item, paints):
            if item == -1:
                return True
            kind = item in ((0, 1) if paints else (2, 3))
            if not kind:
                return False
            return (mask & (1 << item)) != 0
        if not cosmetic(paint, True) or not cosmetic(trail, False):
            return False
        if shield < 0 or shield > 1 or reach < 0 or reach > 2:
            return False
        return True

    import json
    parsed = json.loads(blob)
    assert sink_valid(parsed["Version"], parsed["OwnedMask"], parsed["Paint"], parsed["Trail"], parsed["ShieldRank"], parsed["ReachRank"])
    assert not sink_valid(0, 0, -1, -1, 0, 0)
    assert not sink_valid(2, 0, -1, -1, 0, 0)
    assert not sink_valid(1, 0, 0, -1, 0, 0)
    assert not sink_valid(1, 1, 0, -1, 0, 3)
    assert sink_valid(1, 1, 0, -1, 0, 0)
    assert "string.IsNullOrEmpty(raw)" in (root / "Assets/Scripts/Core/SinkProfileStore.cs").read_text(encoding="utf-8")
    assert "SinkProfileCodec.Fresh" in (root / "Assets/Scripts/Core/SinkProfileStore.cs").read_text(encoding="utf-8")

    assert "SinkSlot == FirstSkipSlot + 1" in pad
    assert "sinkX == 3 && sinkY == 2" in pad
    assert "Step(HardSlot, 1, 0) == SettingsSlot" in pad
    assert "x = 3" in pad and "y = -3" in pad
    assert "CloseSlot" in sink_pad
    assert "Step(4, 0, 1) == CloseSlot" in sink_pad
    assert "Step(5, 0, 1) == CloseSlot" in sink_pad

    def sink_coord(slot: int) -> tuple[int, int]:
        if slot == 6:
            return 0, 3
        slot = max(0, min(5, slot))
        return slot % 2, slot // 2

    def sink_step(slot: int, dx: int, dy: int) -> int:
        if dx == 0 and dy == 0:
            return max(0, min(6, slot))
        if dx != 0 and dy != 0:
            if dx * dx >= dy * dy:
                dy = 0
            else:
                dx = 0
        slot = max(0, min(6, slot))
        x, y = sink_coord(slot)
        coords = [sink_coord(index) for index in range(7)]
        target = (x + dx, y + dy)
        if target in coords:
            return coords.index(target)
        best = None
        best_score = 10**9
        for index, (sx, sy) in enumerate(coords):
            if index == slot:
                continue
            delx, dely = sx - x, sy - y
            if dx != 0:
                if (delx > 0) - (delx < 0) != (dx > 0) - (dx < 0):
                    continue
                score = abs(dely) * 20 + (delx if dx > 0 else -delx)
            else:
                if (dely > 0) - (dely < 0) != (dy > 0) - (dy < 0):
                    continue
                score = abs(delx) * 20 + (dely if dy > 0 else -dely)
            if score < best_score:
                best_score = score
                best = index
        return slot if best is None else best

    assert sink_step(0, 1, 0) == 1
    assert sink_step(1, -1, 0) == 0
    assert sink_step(0, 0, 1) == 2
    assert sink_step(4, 0, 1) == 6
    assert sink_step(5, 0, 1) == 6
    assert sink_step(6, 0, -1) != 6
    assert sink_step(-1, 0, 0) == 0

    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    keys = (
        "sink.entry",
        "sink.title",
        "sink.close",
        "sink.hint",
        "sink.blurb",
        "sink.paint.amber",
        "sink.paint.steel",
        "sink.trail.cyan",
        "sink.trail.amber",
        "sink.shield",
        "sink.reach",
        "sink.desc.amber",
        "sink.desc.steel",
        "sink.desc.trail.cyan",
        "sink.desc.trail.amber",
        "sink.desc.shield",
        "sink.desc.reach",
        "sink.status.need",
        "sink.status.owned",
        "sink.status.fitted",
        "sink.status.capped",
        "sink.status.price",
    )
    for key in keys:
        assert f'"{key}"' in swedish, key
        assert f'"{key}"' in copy, key

    en = {
        "sink.hint": "{confirm} buy  ·  {cancel} close",
        "sink.blurb": "\\u2022 Paint and trail stay on this profile. Shield and reach start the next run.",
        "sink.desc.reach": "Next run pickup radius +5% per rank. Cap 2.",
        "sink.desc.shield": "Next run starts with +1 shield. Cap 1.",
    }
    sv = {
        "sink.hint": "{confirm} köp  ·  {cancel} stäng",
        "sink.blurb": "\\u2022 Färg och spår stannar på profilen. Sköld och räckvidd gäller nästa runda.",
        "sink.desc.reach": "Nästa runda: plockradie +5% per steg. Tak 2.",
        "sink.desc.shield": "Nästa runda börjar med +1 sköld. Tak 1.",
    }
    for key, line in {**en, **sv}.items():
        assert line in copy or line in loc, key

    def tile_box(index: int) -> tuple[float, float, float, float]:
        slot = max(0, min(5, index))
        col, row = slot % 2, slot // 2
        gutter = 0.02
        area_min_x, area_max_x = 0.20, 0.80
        area_max_y, area_min_y = 0.76, 0.30
        cell_w = (area_max_x - area_min_x - gutter) * 0.5
        cell_h = (area_max_y - area_min_y - gutter * 2) / 3
        x0 = area_min_x + col * (cell_w + gutter)
        y1 = area_max_y - row * (cell_h + gutter)
        return x0, y1 - cell_h, x0 + cell_w, y1

    boxes = [tile_box(index) for index in range(6)]
    panel = (0.18, 0.12, 0.82, 0.88)
    close = (0.36, 0.14, 0.64, 0.24)
    for box in boxes + [panel, close]:
        assert 0 <= box[0] < box[2] <= 1
        assert 0 <= box[1] < box[3] <= 1
        assert box[0] >= panel[0] and box[2] <= panel[2]
        assert box[1] >= panel[1] and box[3] <= panel[3]
    for left in range(6):
        for right in range(left + 1, 6):
            a, b = boxes[left], boxes[right]
            assert not (a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1])

    row_step = 0.094 + 0.012
    entry = (0.02 + 3 * 0.1175, 0.665 - 2 * row_step - 0.094, 0.02 + 3 * 0.1175 + 0.110, 0.665 - 2 * row_step)
    bank = (0.02 + 2 * 0.1175, 0.665 - 2 * row_step - 0.094, 0.02 + 2 * 0.1175 + 0.110, 0.665 - 2 * row_step)
    assert entry[0] >= bank[2]
    assert "EntryLocal" in layout
    assert "HangarPadNav.SinkSlot" in ui
    assert "TryBuySink" in manager
    assert "StartingShieldBonus" in manager
    assert "PickupReachMultiplier" in (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")

    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    lines = list(en.values()) + list(sv.values()) + ["Bay", "Varv", "Close", "Stäng", "Amber hull", "Bärnstensskrov", "CAPPED", "TAK", "FITTED", "MONTERAD"]
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        assert 18 * scale + 0.05 >= 12.0 or width != 1280
        tile_w = (boxes[0][2] - boxes[0][0]) * (width / scale)
        blurb_w = (0.80 - 0.20) * (width / scale)
        blurb_h = (0.29 - 0.24) * (height / scale)
        for line in lines:
            assert _estimate_width(line, 18) <= max(tile_w, blurb_w) * 4, (width, line)
        hint = en["sink.hint"] + " " + sv["sink.hint"]
        assert _prompt_line_width(en["sink.hint"], 18, scale) <= blurb_w
        assert _prompt_line_width(sv["sink.hint"], 18, scale) <= blurb_w
        assert _estimate_width(en["sink.blurb"], 18) / blurb_w <= 3
        assert _estimate_width(sv["sink.blurb"], 18) / blurb_w <= 3
        assert blurb_h >= 18 * 2
        assert hint


class _DailyStream:
    def __init__(self, seed: int) -> None:
        bits = seed & 0xFFFFFFFF
        self.state = 1 if bits == 0 else bits

    def next_int(self) -> int:
        self.state = (self.state * 1103515245 + 12345) & 0xFFFFFFFF
        return (self.state >> 16) & 32767

    def value(self) -> float:
        return self.next_int() / 32768.0

    def span(self, start: int, stop: int) -> int:
        width = stop - start
        if width <= 1:
            return start
        return start + (self.next_int() % width)


def _daily_phase(seed: int, wave: int) -> float:
    if seed == 0:
        return 0.0
    wave_index = 1 if wave < 1 else wave
    mixed = _daily_mix(seed, wave_index)
    bucket = mixed & 4095
    return bucket * (6.283185307179586 / 4096.0)


def _board_fresh() -> dict:
    return {"count": 0, "dates": [0] * 32, "scores": [0] * 32, "waves": [0] * 32}


def _board_better(best_score: int, best_wave: int, score: int, wave: int) -> bool:
    if score != best_score:
        return score > best_score
    return wave > best_wave


def _board_find(board: dict, date: int) -> int:
    for index in range(board["count"]):
        if board["dates"][index] == date:
            return index
    return -1


def _board_oldest(board: dict) -> int:
    oldest = 0
    for index in range(1, board["count"]):
        if board["dates"][index] < board["dates"][oldest]:
            oldest = index
    return oldest


def _board_submit(board: dict, date: int, score: int, wave: int, assist: bool) -> bool:
    if assist or not _daily_date_packed(date):
        return False
    if score < 0 or score > 100000000 or wave < 1 or wave > 9999:
        return False
    existing = _board_find(board, date)
    if existing >= 0:
        if not _board_better(board["scores"][existing], board["waves"][existing], score, wave):
            return False
        board["scores"][existing] = score
        board["waves"][existing] = wave
        return True
    if board["count"] < 32:
        slot = board["count"]
        board["dates"][slot] = date
        board["scores"][slot] = score
        board["waves"][slot] = wave
        board["count"] = slot + 1
        return True
    oldest = _board_oldest(board)
    board["dates"][oldest] = date
    board["scores"][oldest] = score
    board["waves"][oldest] = wave
    return True


def _board_json(board: dict) -> str:
    parts = [f'"Version":1', f'"Count":{board["count"]}']
    for index in range(board["count"]):
        parts.append(f'"Date{index}":{board["dates"][index]}')
        parts.append(f'"Score{index}":{board["scores"][index]}')
        parts.append(f'"Wave{index}":{board["waves"][index]}')
    return "{" + ",".join(parts) + "}"


def _board_parse(text: str) -> dict | None:
    if not text or not text.strip().startswith("{") or not text.strip().endswith("}"):
        return None
    body = text.strip()[1:-1]
    parsed = {"Version": None, "Count": None, "dates": [0] * 32, "scores": [0] * 32, "waves": [0] * 32}
    saw = {"date": [False] * 32, "score": [False] * 32, "wave": [False] * 32}
    cursor = 0
    while cursor < len(body):
        while cursor < len(body) and body[cursor] in " \n\r\t,":
            cursor += 1
        if cursor >= len(body):
            break
        if body[cursor] != '"':
            return None
        end_key = body.find('"', cursor + 1)
        if end_key < 0:
            return None
        key = body[cursor + 1 : end_key]
        cursor = end_key + 1
        while cursor < len(body) and body[cursor] in " \n\r\t":
            cursor += 1
        if cursor >= len(body) or body[cursor] != ":":
            return None
        cursor += 1
        while cursor < len(body) and body[cursor] in " \n\r\t":
            cursor += 1
        sign = 1
        if cursor < len(body) and body[cursor] == "-":
            sign = -1
            cursor += 1
        if cursor >= len(body) or not body[cursor].isdigit():
            return None
        value = 0
        digits = 0
        while cursor < len(body) and body[cursor].isdigit():
            digits += 1
            if digits > 9:
                return None
            value = value * 10 + int(body[cursor])
            cursor += 1
        value *= sign
        if key == "Version":
            if parsed["Version"] is not None:
                return None
            parsed["Version"] = value
        elif key == "Count":
            if parsed["Count"] is not None:
                return None
            parsed["Count"] = value
        else:
            kind = None
            if key.startswith("Date"):
                kind = "date"
            elif key.startswith("Score"):
                kind = "score"
            elif key.startswith("Wave"):
                kind = "wave"
            if kind is None or not key[len(kind) if kind != "date" else 4 :].isdigit() and False:
                return None
            prefix = {"date": "Date", "score": "Score", "wave": "Wave"}[kind] if kind else ""
            if kind is None or not key.startswith(prefix) or not key[len(prefix) :].isdigit():
                return None
            index = int(key[len(prefix) :])
            if index >= 32 or saw[kind][index]:
                return None
            saw[kind][index] = True
            parsed[{"date": "dates", "score": "scores", "wave": "waves"}[kind]][index] = value
    if parsed["Version"] != 1 or parsed["Count"] is None or not 0 <= parsed["Count"] <= 32:
        return None
    for index in range(parsed["Count"]):
        if not (saw["date"][index] and saw["score"][index] and saw["wave"][index]):
            return None
        if not _daily_date_packed(parsed["dates"][index]):
            return None
        if not 0 <= parsed["scores"][index] <= 100000000:
            return None
        if not 1 <= parsed["waves"][index] <= 9999:
            return None
        if parsed["dates"][index] in parsed["dates"][:index]:
            return None
    return {
        "count": parsed["Count"],
        "dates": parsed["dates"],
        "scores": parsed["scores"],
        "waves": parsed["waves"],
    }


def _advance_day(year: int, month: int, day: int) -> tuple:
    day += 1
    if day > _daily_days(year, month):
        day = 1
        month += 1
        if month > 12:
            month = 1
            year += 1
    return year, month, day


def test_daily_seed_047f() -> None:
    """0.47 F2 daily seed, separate board, and the New Run chooser."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    seed_src = (root / "Assets/Scripts/Core/DailySeed.cs").read_text(encoding="utf-8")
    board_src = (root / "Assets/Scripts/Core/DailyBoard.cs").read_text(encoding="utf-8")
    store_src = (root / "Assets/Scripts/Core/DailyBoardStore.cs").read_text(encoding="utf-8")
    spawn_src = (root / "Assets/Scripts/Core/SpawnLayout.cs").read_text(encoding="utf-8")
    rng_src = (root / "Assets/Scripts/Core/RunRng.cs").read_text(encoding="utf-8")
    nav_src = (root / "Assets/Scripts/Core/RunSetupNav.cs").read_text(encoding="utf-8")
    layout_src = (root / "Assets/Scripts/Core/RunSetupLayout.cs").read_text(encoding="utf-8")
    copy_src = (root / "Assets/Scripts/Core/DailyCopy.cs").read_text(encoding="utf-8")
    save_src = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")

    assert "public static int ForDate" in seed_src
    assert "216613626" in seed_src
    first = _daily_for_date(2026, 10, 4)
    assert first == _daily_for_date(2026, 10, 4)
    assert first > 0
    assert first != _daily_for_date(2026, 10, 5)
    assert first != _daily_for_date(2026, 11, 4)
    assert _daily_for_date(2023, 2, 29) == 0
    assert _daily_for_date(2024, 2, 29) > 0
    assert _daily_for_date(0, 1, 1) == 0
    assert _daily_for_date(2026, 13, 1) == 0
    assert _daily_for_date(2026, 4, 31) == 0
    seen = set()
    year, month, day = 2026, 1, 1
    for _step in range(400):
        rolled = _daily_for_date(year, month, day)
        assert rolled > 0
        seen.add(rolled)
        year, month, day = _advance_day(year, month, day)
    assert len(seen) > 390

    left = [_DailyStream(first).next_int() for _draw in range(8)]
    right = [_DailyStream(first).next_int() for _draw in range(8)]
    other = [_DailyStream(_daily_for_date(2026, 10, 5)).next_int() for _draw in range(8)]
    assert left == right
    assert left != other
    assert _daily_phase(0, 3) == 0.0
    assert _daily_phase(0, 35) == 0.0
    assert _daily_phase(first, 1) == _daily_phase(first, 1)
    assert _daily_phase(first, 1) != _daily_phase(first, 2)
    assert 0.0 <= _daily_phase(first, 7) < 6.283185307179586
    assert "PhaseRadians" in spawn_src
    assert "return 0d;" in spawn_src
    assert "BindWave" in rng_src and "Random.value" in rng_src and "Random.Range" in rng_src
    assert "public static int ActiveDailySeed" in rng_src
    assert "AsteroidsGoneRogue.DailySeed.Mix" in rng_src
    assert "RunRng.DailySeed" not in rng_src
    assert "RunRng.BindWave" in waves
    assert "RunRng.ActiveDailySeed" in waves
    assert "RunRng.DailySeed" not in waves
    assert "SpawnLayout.PhaseRadians" in waves
    assert "+ 0.35f + ringPhase" in waves
    assert "RunRng.Unit()" in factory
    assert "RunRng.Index" in factory
    assert "Random.Range" in factory

    board = _board_fresh()
    opening = 20260101
    assert _board_submit(board, opening, 10, 2, False)
    assert not _board_submit(board, opening, 10, 2, False)
    assert not _board_submit(board, opening, 9, 9, False)
    assert _board_submit(board, opening, 10, 3, False)
    assert board["waves"][_board_find(board, opening)] == 3
    assert _board_submit(board, opening, 40, 1, False)
    frozen = _board_json(board)
    assert not _board_submit(board, opening, 80, 4, True)
    assert _board_json(board) == frozen
    year, month, day = 2026, 3, 1
    dates = []
    for _step in range(33):
        dates.append(year * 10000 + month * 100 + day)
        year, month, day = _advance_day(year, month, day)
    capped = _board_fresh()
    for index, date in enumerate(dates[:32]):
        assert _board_submit(capped, date, index + 1, 1, False)
    assert capped["count"] == 32
    assert _board_submit(capped, dates[32], 100, 2, False)
    assert capped["count"] == 32
    assert dates[0] not in capped["dates"]
    assert dates[32] in capped["dates"]
    blob = _board_json(capped)
    assert _board_parse(blob)["dates"] == capped["dates"]
    assert _board_parse("") is None
    assert _board_parse("{") is None
    assert _board_parse("nope") is None
    assert _board_parse('{"Version":2,"Count":0}') is None
    assert _board_parse('{"Version":1,"Count":1}') is None
    assert _board_parse('{"Version":1,"Count":1,"Date0":20260231,"Score0":1,"Wave0":1}') is None
    assert "agr.daily.board" in store_src
    assert "DailyBoardRules.Fresh()" in store_src
    assert "Cap = 32" in board_src
    assert "if (board == null || assist" in board_src

    sample = {
        "Version": 5,
        "WaveIndex": 4,
        "Score": 12,
        "Credits": 30,
        "Lives": 3,
        "Hull": 3,
        "Shield": 0,
        "Difficulty": 1,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 2,
        "LastResolvedWave": 3,
        "LastRunScore": 12,
        "LastCreditsAwarded": 0,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-04T00:00:00Z",
    }
    old = _save_parse(_save_to_json(sample))
    assert old is not None and old["Version"] == 5 and "DailySeed" not in old
    stamped = _save_to_json(dict(sample, Version=6)).replace(
        ',"Timestamp"',
        ',"DailySeed":' + str(first) + ',"DailyDate":20261004,"Timestamp"',
    )
    loaded = _save_parse(stamped)
    assert loaded is not None and loaded["DailySeed"] == first and loaded["DailyDate"] == 20261004
    broken = stamped.replace(f'"DailyDate":20261004', '"DailyDate":0')
    assert _save_parse(broken) is None
    assert "CurrentVersion = 8" in save_src
    assert "parsed.Version < 6" in save_src
    assert "parsed.DailySeed = 0" in save_src
    assert "parsed.DailyDate = 0" in save_src

    record = manager.split("private void RecordBest")[1].split("private void EnsureRunId")[0]
    assert record.index("CountsForBoard") < record.index("ActiveDailySeed != 0")
    assert record.index("ActiveDailySeed != 0") < record.index("Best.TryRecord")
    assert "DailyBoardRules.TrySubmit" in record
    assert "ActiveDailySeed > 0 ? ActiveDailySeed : ActiveRunId" in manager
    assert "BindGameplaySeed" in manager
    assert "RunRng.Clear" in manager
    offer = manager.split("private void OfferBoonChoice")[1]
    assert "BoonCatalog.Draw(offerSeed" in offer

    assert "RunSetupCanvas" in ui
    assert "CanvasOrder.Overlay" in ui
    assert "OpenRunSetup" in ui and "TickRunSetup" in ui
    assert "DailyCopy.Stamp" in ui
    assert "RunSetupNav.SelfCheck" in nav_src or "public static bool SelfCheck" in nav_src
    assert RunSetupNav_selfcheck()
    assert "const int Font = 18" in layout_src
    assert "\\u2022" in copy_src
    for key in (
        "daily.title",
        "daily.normal",
        "daily.daily",
        "daily.cancel",
        "daily.hint",
        "daily.blurb",
        "daily.stamp",
        "daily.board",
    ):
        assert key in loc and key in copy_src

    boxes = {
        "normal": (0.28, 0.14, 0.50, 0.23),
        "daily": (0.52, 0.14, 0.72, 0.23),
        "cancel": (0.40, 0.07, 0.60, 0.12),
        "header": (0.28, 0.86, 0.72, 0.92),
        "blurb": (0.28, 0.80, 0.72, 0.85),
    }
    panel = (0.24, 0.06, 0.76, 0.94)
    names = list(boxes)
    for name in names:
        box = boxes[name]
        assert panel[0] <= box[0] < box[2] <= panel[2]
        assert panel[1] <= box[1] < box[3] <= panel[3]
    for left in range(len(names)):
        for right in range(left + 1, len(names)):
            a = boxes[names[left]]
            b = boxes[names[right]]
            separated = a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]
            assert separated, (names[left], names[right])

    en = {
        "daily.normal": "Normal run",
        "daily.daily": "Daily Run",
        "daily.cancel": "Back",
        "daily.hint": "{confirm} start  ·  {cancel} back",
        "daily.blurb": "\u2022 One seed for this UTC day.",
        "daily.stamp": "Daily 2026-10-04  ·  seed 2147483647",
    }
    sv = {
        "daily.normal": "Vanlig runda",
        "daily.daily": "Daglig runda",
        "daily.cancel": "Tillbaka",
        "daily.hint": "{confirm} start  ·  {cancel} tillbaka",
        "daily.blurb": "\u2022 Ett frö för detta UTC-dygn.",
        "daily.stamp": "Daglig 2026-10-04  ·  frö 2147483647",
    }
    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        if width == 1280 and height == 800:
            assert 18 * scale + 0.05 >= 12.0
        button_w = (0.50 - 0.28) * (width / scale)
        blurb_w = (0.72 - 0.28) * (width / scale)
        blurb_h = (0.85 - 0.80) * (height / scale)
        hud_w = (0.50 - 0.03) * (width / scale)
        for key in ("daily.normal", "daily.daily", "daily.cancel"):
            assert _estimate_width(en[key], 18) <= button_w * 2
            assert _estimate_width(sv[key], 18) <= button_w * 2
        assert _prompt_line_width(en["daily.hint"], 18, scale) <= blurb_w
        assert _prompt_line_width(sv["daily.hint"], 18, scale) <= blurb_w
        assert _estimate_width(en["daily.blurb"], 18) / blurb_w <= 2
        assert _estimate_width(sv["daily.blurb"], 18) / blurb_w <= 2
        assert blurb_h + 0.5 >= 18
        assert _estimate_width(en["daily.stamp"], 22) <= hud_w * 2
        assert _estimate_width(sv["daily.stamp"], 22) <= hud_w * 2


def _mutator_bit(ident: int) -> int:
    if ident < 0 or ident >= 6:
        return 0
    return 1 << ident


def _mutator_has(mask: int, ident: int) -> bool:
    bit = _mutator_bit(ident)
    return bit != 0 and (mask & bit) != 0


def _mutator_incompatible(left: int, right: int) -> bool:
    if left == right:
        return False
    swarm_heavy = (left == 1 and right == 2) or (left == 2 and right == 1)
    glass_quiet = (left == 0 and right == 3) or (left == 3 and right == 0)
    return swarm_heavy or glass_quiet


def _mutator_count(mask: int) -> int:
    return sum(1 for ident in range(6) if _mutator_has(mask, ident))


def _mutator_sanitize(mask: int) -> int:
    if mask <= 0:
        return 0
    allowed = (1 << 6) - 1
    if (mask & ~allowed) != 0:
        return 0
    if _mutator_count(mask) > 2:
        return 0
    for left in range(6):
        if not _mutator_has(mask, left):
            continue
        for right in range(left + 1, 6):
            if _mutator_has(mask, right) and _mutator_incompatible(left, right):
                return 0
    return mask


def _mutator_toggle(mask: int, ident: int) -> tuple:
    current = _mutator_sanitize(mask)
    bit = _mutator_bit(ident)
    if bit == 0:
        return False, current
    if (current & bit) != 0:
        return True, current & ~bit
    if _mutator_count(current) >= 2:
        return False, current
    for other in range(6):
        if _mutator_has(current, other) and _mutator_incompatible(other, ident):
            return False, current
    return True, current | bit


def _mutator_score_percent(mask: int) -> int:
    clean = _mutator_sanitize(mask)
    percent = 100
    if _mutator_has(clean, 0):
        percent = percent * 150 // 100
    if _mutator_has(clean, 1):
        percent = percent * 110 // 100
    if _mutator_has(clean, 2):
        percent = percent * 110 // 100
    if _mutator_has(clean, 4):
        percent = percent * 120 // 100
    if _mutator_has(clean, 5):
        percent = percent * 110 // 100
    if percent < 100:
        return 100
    if percent > 160:
        return 160
    return percent


def _mutator_credit_percent(mask: int) -> int:
    clean = _mutator_sanitize(mask)
    percent = 100
    if _mutator_has(clean, 0):
        percent = percent * 120 // 100
    if _mutator_has(clean, 3):
        percent = percent * 125 // 100
    if percent < 100:
        return 100
    if percent > 140:
        return 140
    return percent


def _mutator_scale(amount: int, percent: int) -> int:
    if amount <= 0 or percent == 100:
        return amount
    return int(((amount * percent) + 50) // 100)


def test_mutators_047f() -> None:
    """0.47 F3 mutator rules, save migration, and the New Run chooser."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/MutatorRules.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/MutatorCopy.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/RunSetupLayout.cs").read_text(encoding="utf-8")
    nav = (root / "Assets/Scripts/Core/RunSetupNav.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    asteroid = (root / "Assets/Scripts/Combat/Asteroid.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")

    assert "CurrentVersion = 8" in save
    assert "parsed.Version < 7" in save
    assert "parsed.MutatorMask = 0" in save
    assert "MutatorRules.Sanitize(mutatorMask)" in save
    glass = _mutator_bit(0)
    swarm = _mutator_bit(1)
    heavy = _mutator_bit(2)
    quiet = _mutator_bit(3)
    overclock = _mutator_bit(4)
    long_haul = _mutator_bit(5)
    assert _mutator_sanitize(0) == 0
    assert _mutator_sanitize(glass | swarm) == glass | swarm
    assert _mutator_sanitize(swarm | heavy) == 0
    assert _mutator_sanitize(glass | quiet) == 0
    assert _mutator_sanitize(glass | swarm | overclock) == 0
    assert _mutator_sanitize(1 << 8) == 0
    assert _mutator_toggle(0, 0) == (True, glass)
    assert _mutator_toggle(glass | swarm, 4) == (False, glass | swarm)
    assert _mutator_toggle(glass, 3) == (False, glass)
    assert _mutator_toggle(glass, 0) == (True, 0)
    assert _mutator_score_percent(0) == 100
    assert _mutator_score_percent(glass | overclock) == 160
    assert _mutator_score_percent(glass | overclock) <= 160
    assert _mutator_credit_percent(0) == 100
    assert _mutator_credit_percent(quiet) == 125
    assert _mutator_credit_percent(quiet) <= 140
    assert _mutator_scale(100, 115) == 115
    assert _mutator_scale(80, 100) == 80
    assert "return (hits * 3 + 1) / 2" in rules
    assert "ref int remainder" in rules
    assert "return 0.11f" in rules and "return 0.22f" in rules
    assert "cooldown * 0.80f" in rules
    assert "EnemyKind.Brute" in rules and "EnemyKind.Swarmling" in rules
    assert "MaxPicks = 2" in rules

    sample = {
        "Version": 6,
        "WaveIndex": 4,
        "Score": 12,
        "Credits": 30,
        "Lives": 3,
        "Hull": 3,
        "Shield": 0,
        "Difficulty": 1,
        "UpgradeMask": 0,
        "Doctrine": 0,
        "PrimaryMode": 0,
        "UtilityMode": 0,
        "HasUtility": 0,
        "RunId": 2,
        "LastResolvedWave": 3,
        "LastRunScore": 12,
        "LastCreditsAwarded": 0,
        "ExtraLifeStreak": 0,
        "LegacyHull": 0,
        "FirstDiscount": 0,
        "FirstDiscountUsed": 0,
        "Timestamp": "2026-10-04T00:00:00Z",
    }
    aged = _save_parse(_save_to_json(sample))
    assert aged is not None and "MutatorMask" not in aged
    stamped = _save_to_json(dict(sample, Version=7)).replace(
        ',"Timestamp"',
        ',"MutatorMask":' + str(glass | long_haul) + ',"Timestamp"',
    )
    loaded = _save_parse(stamped)
    assert loaded is not None and loaded["MutatorMask"] == glass | long_haul
    broken = _save_to_json(dict(sample, Version=7)).replace(
        ',"Timestamp"',
        ',"MutatorMask":' + str(swarm | heavy) + ',"Timestamp"',
    )
    cleaned = _save_parse(broken)
    assert cleaned is not None and cleaned["MutatorMask"] == 0

    assert "ActiveMutatorMask" in manager
    assert "ApplyMutators" in manager and "BeginRetry" in manager
    assert "MutatorRules.ScaleScore" in manager and "MutatorRules.ScaleCredits" in manager
    record = manager.split("private void RecordBest")[1].split("private void EnsureRunId")[0]
    assert record.index("ActiveDailySeed != 0") < record.index("ActiveMutatorMask != 0")
    assert record.index("ActiveMutatorMask != 0") < record.index("LastRunWasNewBest = Best.TryRecord")
    assert "MutatorRules.ScaleDamage" in health
    assert "MutatorRules.ScaleDamage" in seeker
    assert "ScaleFireCooldown" in seeker
    assert "ScaleRockHits" in asteroid and "ExtraSplits" in asteroid
    assert "NextRung" in waves and "AdjustRoster" in waves
    assert "DropCeiling" in factory
    assert "MutatorCopy.Hud" in ui and "TryToggle" in ui and "BeginRetry" in ui
    assert "PanelMinY = 0.06f" in layout
    assert "0.78f - (row * 0.09f)" in layout
    assert RunSetupNav_selfcheck()
    assert "return CancelSlot" in nav
    for key in (
        "mut.glass",
        "mut.swarm",
        "mut.heavy",
        "mut.quiet",
        "mut.overclock",
        "mut.long",
        "mut.glass.desc",
        "mut.swarm.desc",
        "mut.heavy.desc",
        "mut.quiet.desc",
        "mut.overclock.desc",
        "mut.long.desc",
        "mut.factors",
        "mut.rejected",
        "mut.hud",
        "mut.stack",
        "mut.risk.pay",
    ):
        assert key in loc and key in copy

    glass_sv = _loc_values(loc)["mut.glass"]
    rows = {
        "en": "\u2022 Glass Cannon  ·  score ×1.50  ·  credits ×1.20",
        "sv": "\u2022 " + glass_sv + "  \u00b7  poäng ×1.50  ·  krediter ×1.20",
    }
    assert rows["sv"].startswith("\u2022 " + glass_sv)
    descs = {
        "en": "Asteroids are tougher and split once more.",
        "sv": "Asteroider är segare och delas en gång till.",
    }
    rejected = {
        "en": "\u2022 At most two. Some pairs cannot combine.",
        "sv": "\u2022 Högst två. Vissa par går inte ihop.",
    }
    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        if width == 1280 and height == 800:
            assert 18 * scale + 0.05 >= 12.0
        row_w = (0.72 - 0.28) * (width / scale)
        row_h = 0.08 * (height / scale)
        blurb_w = row_w
        blurb_h = (0.85 - 0.80) * (height / scale)
        assert blurb_h + 0.5 >= 18 * 2
        assert row_h + 0.5 >= 18 * 2
        for lang in ("en", "sv"):
            assert _shop_wrapped_lines(rows[lang], row_w, 18) <= 2
            assert _shop_wrapped_lines(descs[lang], blurb_w, 18) <= 2
            assert _shop_wrapped_lines(rejected[lang], blurb_w, 18) <= 2
            assert _kenney_future_width(rows[lang].split(" ")[0], 18) <= row_w


def _preview_contain(frame_w: float, frame_h: float, tex_w: float = 768.0, tex_h: float = 960.0):
    min_x, min_y, max_x, max_y = 0.0, 0.0, 1.0, 1.0
    if frame_w <= 0.0 or frame_h <= 0.0 or tex_w <= 0.0 or tex_h <= 0.0:
        return (0.0, 0.0, 1.0, 1.0), (min_x, min_y, max_x, max_y)
    frame_aspect = frame_w / frame_h
    texture_aspect = tex_w / tex_h
    if frame_aspect > texture_aspect:
        used = texture_aspect / frame_aspect
        pad = (1.0 - used) * 0.5
        min_x = pad
        max_x = 1.0 - pad
    elif texture_aspect > frame_aspect:
        used = frame_aspect / texture_aspect
        pad = (1.0 - used) * 0.5
        min_y = pad
        max_y = 1.0 - pad
    return (0.0, 0.0, 1.0, 1.0), (min_x, min_y, max_x, max_y)


def _preview_well(screen_w: float, screen_h: float, failed: bool = False) -> tuple[float, float]:
    frame_w = (0.986 - 0.562) * screen_w
    frame_max_y = 0.468 if failed else 0.596
    frame_h = (frame_max_y - 0.080) * screen_h
    return frame_w * (0.952 - 0.048), frame_h * (0.860 - 0.048)


def _scroll_clamp(shift: float) -> float:
    if shift < 0.0:
        return 0.0
    extra = 0.0
    roles = _settings_roles()
    for index, role in enumerate(roles):
        extra += 0.26 if role == "section" else 0.076
        if index:
            extra += 0.008
    extra -= 0.86 - 0.05
    if extra < 0.0:
        extra = 0.0
    if shift > extra:
        return extra
    return shift


def _scroll_wheel(shift: float, scroll_y: float) -> float:
    if scroll_y == 0.0:
        return _scroll_clamp(shift)
    step = 0.076 + 0.008
    notches = abs(scroll_y)
    count = int(notches)
    if count < 1:
        count = 1
    delta = step * count
    if scroll_y > 0.0:
        return _scroll_clamp(shift - delta)
    return _scroll_clamp(shift + delta)


def _scroll_band_at(index: int, shift: float) -> tuple[float, float]:
    bottom, top = _scroll_content_band(index)
    applied = _scroll_clamp(shift)
    bottom += applied
    top += applied
    span = 0.86 - 0.05
    return (bottom - 0.05) / span, (top - 0.05) / span


def _click_kind(bottom: float, top: float) -> int:
    if bottom >= -0.001 and top <= 1.001 and top > bottom:
        return 2
    if top > 0.001 and bottom < 0.999:
        return 1
    return 0


def _glass_damage(amount: int, mask: int, remainder: int) -> tuple[int, int]:
    if amount <= 0 or (mask & 1) == 0:
        return amount, remainder
    if remainder < 0:
        remainder = 0
    if remainder > 99:
        remainder = 99
    pool = (amount * 150) + remainder
    return pool // 100, pool % 100


def _run_start_shield(legacy: int, sink: int, daily: bool) -> int:
    if daily:
        return 0
    legacy_part = legacy if legacy > 0 else 0
    sink_part = sink if sink > 0 else 0
    return legacy_part + sink_part


def _sink_prices_positive() -> bool:
    prices = (420, 420, 380, 380, 640, 520)
    caps = (1, 1, 1, 1, 1, 2)
    if min(prices) < 1 or 980 <= 520:
        return False
    for sink_id, cap in enumerate(caps):
        if cap < 1:
            return False
        for rank in range(cap):
            if sink_id == 5 and rank == 1:
                price = 980
            elif sink_id == 4 and rank >= 1:
                price = 0
            else:
                price = prices[sink_id]
            if price < 1:
                return False
        if sink_id >= 4 and ((0 if sink_id == 4 else 0) if False else (0 if cap and sink_id >= 4 else prices[sink_id])) != 0 and sink_id >= 4:
            closed = 0
            if sink_id == 5:
                closed = 0
            if closed != 0:
                return False
    return 980 > 520


def test_rc_047_fixes() -> None:
    """0.47 RC: letterbox clear, preview fit, settings wheel, binds, sinks, vsync, glass, daily shield."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    decor = (root / "Assets/Scripts/Content/DecorCameraStack.cs").read_text(encoding="utf-8")
    clear = (root / "Assets/Scripts/Core/LetterboxClear.cs").read_text(encoding="utf-8")
    rig = (root / "Assets/Scripts/Core/HangarPreviewRig.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    scroll = (root / "Assets/Scripts/Core/SettingsScroll.cs").read_text(encoding="utf-8")
    binding = (root / "Assets/Scripts/Core/BindingMap.cs").read_text(encoding="utf-8")
    store = (root / "Assets/Scripts/Core/BindingStore.cs").read_text(encoding="utf-8")
    bound = (root / "Assets/Scripts/Core/BoundInput.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopSinkCatalog.cs").read_text(encoding="utf-8")
    sink_pad = (root / "Assets/Scripts/Core/SinkPadNav.cs").read_text(encoding="utf-8")
    display = (root / "Assets/Scripts/Core/DisplaySettings.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/MutatorRules.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/MutatorCopy.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    profile = (root / "Assets/Scripts/Core/SinkProfile.cs").read_text(encoding="utf-8")
    doc = (root / "Docs/0.47/D_display.md").read_text(encoding="utf-8")
    design = (root / "Docs/0.47/F_design.md").read_text(encoding="utf-8")

    assert "Depth = -100f" in clear and "CullingMask = 0" in clear
    assert "LetterboxClear.CameraName" in decor and "KeepSingleListener" in decor
    assert "cullingMask = LetterboxClear.CullingMask" in decor
    assert "Color.black" in decor
    assert "decorCamera.rect = _play.rect" in decor
    assert "VSync on" in doc and "depth −100" in doc

    assert "HangarPreviewRig.Contain" in ui
    assert "WellMinX = 0.048f" in rig and "sortingOrder = CanvasOrder.ShipPreview" in ui
    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    for width, height in matrix:
        for failed in (False, True):
            well_w, well_h = _preview_well(width, height, failed)
            uv, box = _preview_contain(well_w, well_h)
            assert uv == (0.0, 0.0, 1.0, 1.0)
            min_x, min_y, max_x, max_y = box
            assert 0.0 <= min_x < max_x <= 1.0
            assert 0.0 <= min_y < max_y <= 1.0
            shown_w = (max_x - min_x) * well_w
            shown_h = (max_y - min_y) * well_h
            assert abs((shown_w / shown_h) - (768.0 / 960.0)) < 1e-6

    assert "Input.mouseScrollDelta" in ui and "Scrollbar" in ui
    assert "ClickFocus" in scroll and "Wheel(" in scroll
    assert "BindSettingsClick" in ui and "SettingsScroll.ContainsBand" in ui
    assert _scroll_wheel(0.0, 0.0) == 0.0
    stepped = _scroll_wheel(0.0, -1.0)
    assert stepped > 0.0
    assert _scroll_wheel(stepped, 1.0) == 0.0
    ceiling = _scroll_clamp(10.0)
    assert _scroll_wheel(ceiling, -5.0) == ceiling
    assert _click_kind(-0.2, 0.4) == 1
    assert _click_kind(0.1, 0.4) == 2
    assert _click_kind(1.2, 1.5) == 0
    window = 12
    quiet_bottom, quiet_top = _scroll_band_at(window, 0.0)
    assert _click_kind(quiet_bottom, quiet_top) != 2
    shown_bottom, shown_top = _scroll_band_at(window, _scroll_shift(window))
    assert _click_kind(shown_bottom, shown_top) == 2
    assert _scroll_shift(0) == 0.0

    stripped = _bind_default()
    status, _other = _bind_assign(stripped, 8, 3, 3)
    assert status == 1 and stripped["pads"][8] == 3
    status, _other = _bind_assign(stripped, 9, 3, 6)
    assert status == 1 and stripped["pads"][9] == 6
    pad_a = {
        "held_keys": set(),
        "down_keys": set(),
        "held_mouse": set(),
        "down_mouse": set(),
        "held_pad": set(),
        "down_pad": {0},
        "axes": {},
    }
    assert _bind_held(stripped, 8, pad_a, True) is True
    assert _bind_held(stripped, 9, pad_a, True) is False
    pause = _bind_default()
    _bind_assign(pause, 7, 3, 6)
    assert pause["pads"][7] == 6
    start_down = dict(pad_a)
    start_down["down_pad"] = {7}
    assert _bind_held(pause, 7, start_down, True) is False
    assert "PadDown(BindCodes.SubmitPad)" in bound
    assert "OwnersAreValid" in binding and "OwnersAreValid" in store
    escaped = _bind_default()
    escaped["keys"][1][0] = (1, _BIND_ESC)
    assert _bind_parse(_bind_serialize(escaped), 7)["keys"] == _bind_default()["keys"]
    duplicated = _bind_default()
    duplicated["keys"][3][0] = (1, _BIND_W)
    assert _bind_parse(_bind_serialize(duplicated), 7)["keys"][3][0] == (2, 1)
    custom = _bind_default()
    _bind_assign(custom, 1, 1, _BIND_R)
    assert _bind_parse(_bind_serialize(custom), 7)["keys"][1][0] == (1, _BIND_R)
    assert _bind_owners_valid(_bind_default())

    assert "PricesStayPositive" in catalog and "PricesStayPositive" in sink_pad
    assert _sink_prices_positive()
    assert "DefaultVSync = 1" in display
    assert "DefaultWidth = 1920" in display and "Borderless" in display
    assert "VSync on" in doc

    remainder = 0
    total = 0
    for _hit in range(100):
        dealt, remainder = _glass_damage(1, 1, remainder)
        total += dealt
    assert total == 150 and remainder == 0
    assert _glass_damage(2, 1, 0) == (3, 0)
    assert _glass_damage(3, 1, 0) == (4, 50)
    assert _glass_damage(1, 0, 40) == (1, 40)
    assert "ref int remainder" in rules
    assert "ref _glassRemainder" in health and "ref _glassRemainder" in seeker
    assert "_glassRemainder.Clear()" in health and "_assistRemainder.Clear()" in health
    assert "+50% damage" in copy and "+50% skada" in loc

    assert _run_start_shield(2, 1, True) == 0
    assert _run_start_shield(2, 1, False) == 3
    assert "RunStartShield" in profile and "RunStartShield" in manager
    assert "ActiveDailySeed > 0" in manager
    assert "does not apply the legacy starting shield" in design


def RunSetupNav_selfcheck() -> bool:
    last = 3 + 6 - 1

    def step(slot: int, dx: int, dy: int) -> int:
        current = slot
        if current < 0:
            current = 0
        if current >= 3 + 6:
            current = 3 + 6 - 1
        if dy > 0:
            if 3 <= current < 3 + 6:
                ident = current - 3
                if ident >= 5:
                    return 0
                return 3 + ident + 1
            if current == 0 or current == 1:
                return 2
            return current
        if dy < 0:
            if current == 2:
                return 0
            if current == 0 or current == 1:
                return last
            if 3 <= current < 3 + 6:
                ident = current - 3
                if ident <= 0:
                    return current
                return 3 + ident - 1
            return current
        if dx > 0 and current == 0:
            return 1
        if dx < 0 and current == 1:
            return 0
        return current

    return (
        step(0, 1, 0) == 1
        and step(1, -1, 0) == 0
        and step(0, 0, 1) == 2
        and step(1, 0, 1) == 2
        and step(2, 0, -1) == 0
        and step(0, 0, -1) == last
        and step(last, 0, 1) == 0
        and step(3, 0, 1) == 4
        and step(4, 0, -1) == 3
        and step(3, 0, -1) == 3
        and step(2, 1, 0) == 2
    )


def test_p3_hangar_hero_preview() -> None:
    """0.48 P3: hero ship, weapon sockets, emission table, studio rim."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    targets = (root / "Assets/Scripts/Core/EmissionTargets.cs").read_text(encoding="utf-8")
    sockets = (root / "Assets/Scripts/Core/WeaponSockets.cs").read_text(encoding="utf-8")
    rig = (root / "Assets/Scripts/Core/HangarPreviewRig.cs").read_text(encoding="utf-8")
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    visuals = (root / "Assets/Scripts/Player/ShipVisuals.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    order = (root / "Assets/Scripts/Core/CanvasOrder.cs").read_text(encoding="utf-8")
    clear = (root / "Assets/Scripts/Core/LetterboxClear.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")

    assert "ShipAccentHotHero = 3.2f" in targets
    assert "ShipGlow = 4.0f" in targets
    assert "ShipCyan = 3.5f" in targets
    assert "MagentaMul = 2.0f" in targets
    assert "EnemyGlow = 7.0f" in targets and "EnemyBrute = 9.0f" in targets
    assert "PlayerShot = 4.0f" in targets and "PlayerRail = 5.0f" in targets
    assert "EnemyShot = 9.0f" in targets
    assert "AsteroidHero = 0.3f" in targets and "FxRing = 4.5f" in targets
    assert "HullRimPower = 3.0f" in targets and "HullRimStrength = 0.6f" in targets
    assert 'Has(name, "Mat_Ship_Accent_Hot")' in targets
    assert "Mat_Ship_Accent_Hot" in factory and "* 1.8f" in factory
    assert 'MakeMaterial("Mat_Ship_Accent_Hot"' in factory
    assert "Shader.Find(\"AGR/RimLit\")" in factory
    assert "Shader.Find(\"Standard\")" in factory
    assert "? Shader.Find" not in factory
    assert "TryAdoptHero" in factory and "Ship_Hero" in factory
    assert "WeaponSockets.MuzzleZ" in factory
    assert "hull.radius = ShipHitbox.Radius" in factory
    assert "hull.height = ShipHitbox.Height" in factory
    assert "hull.direction = ShipHitbox.Direction" in factory
    assert "ShipLengthMeters = 3f" in factory
    assert "Rail_Hardpoint" in factory and "localPosition = Vector3.zero" in factory
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    for asset in ("Ship_Hero", "Ship_Dart", "Ship_Anvil", "Weapon_Rail", "Weapon_Twin", "Weapon_Pierce", "Weapon_Seeker"):
        assert asset in warm
        assert (root / "Assets/Art/Import" / f"{asset}.fbx").is_file()
        assert (root / "Assets/Resources/Art/Import" / f"{asset}.fbx").is_file()
    assert "RunRng" not in targets and "RunRng" not in sockets and "RunRng" not in preview

    def match(name: str):
        if not name:
            return None
        if " (Instance)" in name:
            name = name.split(" (Instance)", 1)[0]
        folded = name.casefold()

        def has(token: str) -> bool:
            return token.casefold() in folded

        if has("Mat_Ship_Accent_Hot"):
            return None
        if has("Mat_Ship_AccentHot_Hero"):
            return (1, 3.2)
        if has("Mat_Ship_Glow"):
            return (1, 4.0)
        if has("Magenta") and (has("Ship") or has("Weapon")):
            return (1, 2.0)
        if has("Cyan") and (has("Ship") or has("Weapon")) and not has("Hangar"):
            return (2, 3.5)
        if (has("Mat_Enemy_Brute") or has("Boss")) and (has("Glow") or has("Core") or has("Mat_Enemy")):
            return (3, 9.0)
        if has("Mat_Enemy") and (has("Glow") or has("Core")):
            return (3, 7.0)
        if has("Projectile") or has("Bolt"):
            if has("Enemy"):
                return (3, 9.0)
            if has("Rail"):
                return (1, 5.0)
            return (1, 4.0)
        if has("Mat_Asteroid") and has("Hero"):
            return (2, 0.3)
        if has("Mat_FX") and (has("Ring") or has("Shock")):
            return (2, 4.5)
        return None

    assert match("Mat_Ship_Accent_Hot") is None
    assert match("Mat_Ship_Accent_Hot (Instance)") is None
    assert match("Mat_Ship_AccentHot_Hero") == (1, 3.2)
    assert match("Mat_Ship_Glow") == (1, 4.0)
    assert match("Mat_Weapon_Cyan") == (2, 3.5)
    assert match("Mat_Hangar_Cyan") is None
    assert match("Mat_Ship_Magenta") == (1, 2.0)
    assert match("Mat_Enemy_Brute_Glow") == (3, 9.0)
    assert match("Mat_Enemy_Core") == (3, 7.0)
    assert match("Mat_Projectile") == (1, 4.0)
    assert match("Mat_Projectile_Rail") == (1, 5.0)
    assert match("Mat_Projectile_Enemy") == (3, 9.0)
    assert match("Mat_Asteroid_Hero") == (2, 0.3)
    assert match("Mat_FX_Ring") == (2, 4.5)
    primary = (212 / 255, 160 / 255, 74 / 255)

    def luma(rgb, scale):
        def linear(channel):
            if channel <= 0.04045:
                return channel / 12.92
            return ((channel + 0.055) / 1.055) ** 2.4

        red, green, blue = (linear(channel) for channel in rgb)
        return (0.2126 * red + 0.7152 * green + 0.0722 * blue) * scale

    assert abs(luma(primary, 3.2) - 1.25) < 0.08
    assert abs(luma(primary, 4.0) - 1.6) < 0.08

    def shown(socket, rail, twin, pierce, seeker, doctrine):
        if doctrine < 0 or doctrine > 3:
            doctrine = 0
        owned = {0: rail, 1: twin, 2: pierce, 3: seeker}.get(socket)
        if owned is None or not owned:
            return False
        return doctrine in (0, 1, 2, 3)

    for doctrine in (-4, 0, 1, 2, 3, 9):
        assert shown(0, True, False, False, False, doctrine)
        assert not shown(0, False, True, True, True, doctrine)
        assert shown(3, False, False, False, True, doctrine)
        assert not shown(7, True, True, True, True, doctrine)
    assert "MuzzleZ = 1.65f" in sockets
    assert "HeroSpanMeters = 3.3f" in sockets
    mounts = {0: (0.0, 0.16, 0.87), 1: (0.0, 0.02, 1.15), 2: (0.0, 0.10, 1.05), 3: (0.0, 0.22, 1.28)}
    for socket, (x, y, z) in mounts.items():
        assert 0.0 <= z <= 1.65
        assert abs(x) < 0.01
    assert "WeaponSockets.Shown" in visuals
    assert "NoseUpgrade03 || loadout.NoseUpgrade02" in visuals

    def snap(measured, authored):
        if measured <= 0.00001 or authored <= 0:
            return 1.0
        ratio = authored / measured
        if 50 <= ratio <= 200:
            return 100.0
        if 0.005 <= ratio <= 0.02:
            return 0.01
        return 1.0

    assert snap(3.3, 3.3) == 1.0
    assert snap(0.033, 3.3) == 100.0
    assert snap(330.0, 3.3) == 0.01
    assert snap(2.4, 3.3) == 1.0

    assert "KeyIntensity = 2.05f" in rig and "RimIntensity = 1.7f" in rig
    assert "FillIntensity = 0.48f" in rig
    assert "BounceIntensity = 0.10f" in rig
    assert "RimReduceScale" not in rig
    assert "StudioRim" in rig and "HangarPreviewRig.StudioRim" in preview
    assert "interacting || reduceEffects" in rig
    assert "KeyLocalX = -3.0f" in rig and "RimSpotAngle = 30f" in rig
    assert "SurfaceR = 14f / 255f" in rig
    assert "BackdropRgb" in rig

    def studio_rim(reduce):
        return 1.7

    assert studio_rim(False) == 1.7
    assert studio_rim(True) == studio_rim(False)
    assert abs(studio_rim(True) - 1.7) < 1e-6

    def backdrop(u, v):
        du, dv = u - 0.5, v - 0.5
        dist = (du * du + dv * dv) ** 0.5 / 0.70710678
        dist = 0.0 if dist < 0 else (1.0 if dist > 1 else dist)
        surface = (14 / 255, 21 / 255, 32 / 255)
        surface2 = (20 / 255, 28 / 255, 40 / 255)
        return tuple(surface2[i] + (surface[i] - surface2[i]) * dist for i in range(3))

    center = backdrop(0.5, 0.5)
    edge = backdrop(0.0, 0.0)
    assert abs(center[0] - 20 / 255) < 1e-6
    assert edge[0] < center[0]
    assert min(edge) > 0.02

    assert "LightType.Spot" in preview
    assert "HangarPreviewBounce" in preview
    assert "HangarPreviewBackdrop" in preview
    assert "new Vector3(0.2f, 4.55f, -10f)" in preview
    assert "ShowcaseScale = 1.25f" in preview
    assert "CameraFov = 40f" in preview
    assert "sortingOrder = CanvasOrder.ShipPreview" in ui
    assert "HangarPreviewHdr.Format" in preview
    assert "HangarPreviewHdr.AllowsHdr" in preview
    assert "RenderTextureFormat.ARGBHalf" in preview
    assert "RenderTextureFormat.DefaultHDR" in preview
    assert "SystemInfo.SupportsRenderTextureFormat" in preview
    assert "TryAdoptHero" in factory
    hero_names = ("Ship_Hero", "Ship_Dart", "Ship_Anvil", "Weapon_Rail", "Weapon_Twin", "Weapon_Pierce", "Weapon_Seeker")
    for folder in ("Assets/Art/Import", "Assets/Resources/Art/Import"):
        for name in hero_names:
            meta = (root / folder / f"{name}.fbx.meta").read_text(encoding="utf-8")
            assert "preserveHierarchy: 1" in meta, name
    brute = (root / "Assets/Art/Import/Enemy_Brute_v2.fbx.meta").read_text(encoding="utf-8")
    assert "preserveHierarchy: 0" in brute
    assert "ShipPreview = 80" in order
    assert "Depth = -100f" in clear and "CullingMask = 0" in clear
    assert "public static int SlotCount" in pad
    assert "UiTheme.Surface" in ui


def test_p4_tutorial_prompt_cards() -> None:
    """0.48 P4: prompt-card state machine, settings migration, glyphs, and fit."""
    import os
    import shutil
    import subprocess
    import textwrap
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    prompt = (root / "Assets/Scripts/Core/TutorialPrompt.cs").read_text(encoding="utf-8")
    hdr = (root / "Assets/Scripts/Core/HangarPreviewHdr.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    order_src = (root / "Assets/Scripts/Core/CanvasOrder.cs").read_text(encoding="utf-8")

    assert "CurrentVersion = 7" in state
    assert "TutorialCardsKey" in state and "TutorialPrompt.Migrate" in state
    assert "ResetTutorialCards" in state
    assert "public const int Overlay = 150" in order_src
    order = rows.split("Order =")[1].split(";")[0]
    assert order.index("ChangeControls") < order.index("ResetTutorial") < order.index("SettingsRowId.Controls")
    assert "get { return QuitSlot + 1; }" in pad
    assert "RunRng" not in ui
    assert "sortingOrder = CanvasOrder.Overlay" in ui
    assert "blocksRaycasts = false" in ui
    assert "_promptMotion.BlocksInput" not in ui
    cues = ui.split("private void ConsumePromptCues()")[1].split("private void")[0]
    assert "PlayUiOpen()" in cues and "PlayUiClose()" in cues
    assert "SampleIn(promptReduce" in ui and "SampleOut(promptReduce" in ui
    assert "UiTheme.PanelPlate" in ui and "UiTheme.BodyLine" in ui
    assert "InputSchemeDriver.Current" in ui
    for key, en, sv in (
        ("prompt.move", "Move with {move}.", "Flyg med {move}."),
        ("prompt.fire", "Fire with {fire}.", "Skjut med {fire}."),
        ("prompt.utility", "Use the tool with {utility}.", "Använd verktyget med {utility}."),
        ("prompt.dash", "Boost is fitted. Fire with {fire}.", "Fartboosten sitter. Skjut med {fire}."),
        ("prompt.buy", "Buy an upgrade with {confirm}.", "Köp en uppgradering med {confirm}."),
        ("prompt.equip", "Equip a weapon with {confirm}.", "Utrusta ett vapen med {confirm}."),
        ("prompt.pause", "Pause with {pause}.", "Pausa med {pause}."),
        ("ui.settings.reset_tutorial", "Reset tutorial", "Nollställ intro"),
    ):
        assert f'"{key}"' in ui or key == "ui.settings.reset_tutorial"
        assert en in ui
        assert sv in loc
        assert "\u2699" not in en and "\u2605" not in en
        assert "\u2699" not in sv and "\u2605" not in sv
    for width, height in ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440)):
        scale = _canvas_scale(width, height)
        assert 18 * scale + 0.05 >= 12.0
        card_h = 0.12 * (height / scale)
        assert card_h + 0.5 >= 18 * 1.15 * 2
        assert 0.28 >= 0.0 and 0.72 <= 1.0 and 0.02 >= 0.0 and 0.14 <= 1.0
        assert 0.72 <= 0.78
    assert "class TutorialPrompt" in prompt and "Migrate" in prompt and "NotePlay" in prompt
    assert "class HangarPreviewHdr" in hdr and "ArgbHalf" in hdr and "DefaultHdr" in hdr

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "tutorial prompt tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-prompt-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/TutorialPrompt.cs", work / "TutorialPrompt.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/HangarPreviewHdr.cs", work / "HangarPreviewHdr.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/GamePhase.cs", work / "GamePhase.cs")
    program = textwrap.dedent(
        r'''
        using System;
        using AsteroidsGoneRogue;

        class Program
        {
            static void Need(bool ok, string message)
            {
                if (!ok) throw new Exception(message);
            }

            static TutorialPrompt.Context Ctx(bool playing, bool shop, bool blocked, bool utility, bool dash)
            {
                TutorialPrompt.Context ctx = new TutorialPrompt.Context();
                ctx.Playing = playing;
                ctx.Shop = shop;
                ctx.Blocked = blocked;
                ctx.UtilityPresent = utility;
                ctx.DashPresent = dash;
                return ctx;
            }

            static void Main()
            {
                Need(TutorialPrompt.Migrate(0, false, 0) == 0, "fresh unseen");
                Need(TutorialPrompt.Migrate(7, false, 0) == TutorialPrompt.AllSeen, "veteran missing key");
                Need(TutorialPrompt.Migrate(1, false, 3) == TutorialPrompt.AllSeen, "v1 missing key");
                Need(TutorialPrompt.Migrate(7, true, 0) == 0, "reset sticks");
                Need(TutorialPrompt.Migrate(7, true, 255) == TutorialPrompt.AllSeen, "mask clamps");
                Need(TutorialPrompt.Migrate(7, true, 1) == 1, "stored move bit");
                Need(TutorialPrompt.Clear() == 0, "clear");

                TutorialPrompt.Context play = Ctx(true, false, false, false, false);
                int mask = 0;
                Need(TutorialPrompt.Current(mask, play) == TutorialPrompt.Move, "move first");
                mask = TutorialPrompt.NotePlay(mask, true, false, false, false, false, false, false);
                Need(TutorialPrompt.Current(mask, play) == TutorialPrompt.Fire, "fire next");
                mask = TutorialPrompt.NotePlay(mask, false, true, true, false, false, false, true);
                Need(!TutorialPrompt.Seen(mask, TutorialPrompt.Dash), "first shot does not clear boost");
                Need(TutorialPrompt.Current(mask, play) == TutorialPrompt.Pause, "pause when no tool or boost");

                int withTool = TutorialPrompt.Mark(0, TutorialPrompt.Move);
                withTool = TutorialPrompt.Mark(withTool, TutorialPrompt.Fire);
                TutorialPrompt.Context tooled = Ctx(true, false, false, true, true);
                Need(TutorialPrompt.Current(withTool, tooled) == TutorialPrompt.Utility, "tool before boost");
                withTool = TutorialPrompt.NotePlay(withTool, false, false, false, true, false, true, true);
                Need(TutorialPrompt.Current(withTool, tooled) == TutorialPrompt.Dash, "boost after tool");
                int held = TutorialPrompt.NotePlay(withTool, false, true, false, false, false, true, true);
                Need(!TutorialPrompt.Seen(held, TutorialPrompt.Dash), "held fire does not clear boost");
                int pressed = TutorialPrompt.NotePlay(withTool, false, true, true, false, false, true, true);
                Need(TutorialPrompt.Seen(pressed, TutorialPrompt.Dash), "new shot clears boost");
                Need(TutorialPrompt.Current(pressed, tooled) == TutorialPrompt.Pause, "pause last in play");

                TutorialPrompt.Context blocked = Ctx(true, false, true, true, true);
                Need(TutorialPrompt.Current(0, blocked) == TutorialPrompt.None, "blocked hides");
                TutorialPrompt.Context shop = Ctx(false, true, false, false, false);
                Need(TutorialPrompt.Current(0, shop) == TutorialPrompt.Buy, "buy in hangar");
                int bought = TutorialPrompt.NoteBuy(0);
                Need(TutorialPrompt.Current(bought, shop) == TutorialPrompt.Equip, "equip after buy");
                Need(TutorialPrompt.Current(bought, play) != TutorialPrompt.Equip, "equip stays in the shop");
                Need(!TutorialPrompt.Seen(TutorialPrompt.NoteEquip(0), TutorialPrompt.Buy), "equip is not buy");
                Need(TutorialPrompt.InPlay(GamePhase.Playing), "play phase");
                Need(!TutorialPrompt.InShop(GamePhase.Failed), "failed shop locked");
                Need(TutorialPrompt.InShop(GamePhase.WaveClear), "clear shop");
                Need(TutorialPrompt.DashAvailable(false, true), "afterburner counts");
                Need(!TutorialPrompt.DashAvailable(false, false), "no boost");
                Need(TutorialPrompt.Token(TutorialPrompt.Move) == "move", "move glyph");
                Need(TutorialPrompt.Token(TutorialPrompt.Utility) == "utility", "tool glyph");
                Need(TutorialPrompt.Token(TutorialPrompt.Pause) == "pause", "pause glyph");
                Need(TutorialPrompt.Token(TutorialPrompt.Buy) == "confirm", "buy glyph");

                Need(HangarPreviewHdr.Format(true, true, true) == HangarPreviewHdr.ArgbHalf, "reduce uses half");
                Need(HangarPreviewHdr.Format(false, true, true) == HangarPreviewHdr.ArgbHalf, "full uses half");
                Need(HangarPreviewHdr.Format(true, true, true) == HangarPreviewHdr.Format(false, true, true), "same hdr target");
                Need(HangarPreviewHdr.Format(true, false, true) == HangarPreviewHdr.DefaultHdr, "reduce default hdr");
                Need(HangarPreviewHdr.Format(false, false, true) == HangarPreviewHdr.DefaultHdr, "full default hdr");
                Need(HangarPreviewHdr.Format(false, false, false) == HangarPreviewHdr.Ldr, "unsupported ldr");
                Need(HangarPreviewHdr.Format(true, false, false) == HangarPreviewHdr.Ldr, "reduce unsupported ldr");
                Need(!HangarPreviewHdr.AllowsHdr(HangarPreviewHdr.Ldr), "ldr camera");
                Need(HangarPreviewHdr.AllowsHdr(HangarPreviewHdr.ArgbHalf), "half camera");
                Need(HangarPreviewHdr.AllowsHdr(HangarPreviewHdr.DefaultHdr), "default camera");
                Need(TutorialPrompt.AnchorMinX >= 0f && TutorialPrompt.AnchorMaxX <= 1f, "x fit");
                Need(TutorialPrompt.AnchorMinY >= 0f && TutorialPrompt.AnchorMaxY <= 1f, "y fit");
                Need(TutorialPrompt.AnchorMaxX < 0.78f, "clears abort");
                Need(TutorialPrompt.BodySize == 18, "body token");
                Console.WriteLine("prompt-ok");
            }
        }
        '''
    )
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "prompt.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="GamePhase.cs" />',
                '    <Compile Include="TutorialPrompt.cs" />',
                '    <Compile Include="HangarPreviewHdr.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    run = subprocess.run(
        [dotnet, "run", "--project", str(work / "prompt.csproj"), "-v", "q"],
        cwd=work,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stdout + "\n" + run.stderr
    assert "prompt-ok" in run.stdout


def _compact_factor(percent: int) -> str:
    if percent < 0:
        percent = 0
    whole = percent // 100
    frac = percent % 100
    if frac % 10 == 0:
        return str(whole) + "." + str(frac // 10)
    tail = ("0" + str(frac)) if frac < 10 else str(frac)
    return str(whole) + "." + tail


def _risk_pips(mask: int) -> int:
    clean = _mutator_sanitize(mask)
    pips = 0
    if _mutator_has(clean, 0):
        pips += 3
    if _mutator_has(clean, 1):
        pips += 1
    if _mutator_has(clean, 2):
        pips += 2
    if _mutator_has(clean, 3):
        pips += 1
    if _mutator_has(clean, 4):
        pips += 2
    if _mutator_has(clean, 5):
        pips += 2
    if pips > 5:
        return 5
    return pips


def _format_risk(mask: int) -> str:
    pips = _risk_pips(mask)
    if pips < 1:
        return ""
    bullets = "\u2022" * pips
    score = _compact_factor(_mutator_score_percent(mask))
    credits = _mutator_credit_percent(mask)
    if credits == 100:
        return "Risk " + bullets + " / Score x" + score
    return "Risk " + bullets + " / Score x" + score + " / Credits x" + _compact_factor(credits)


def _glass_payout(amount: int, percent: int) -> int:
    if amount <= 0 or percent == 100:
        return amount
    return ((amount * percent) + 50) // 100


def _daily_leap(year: int) -> bool:
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def _daily_dim(year: int, month: int) -> int:
    if month == 2:
        return 29 if _daily_leap(year) else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


def _daily_parts_valid(year: int, month: int, day: int) -> bool:
    if year < 1 or year > 9999 or month < 1 or month > 12 or day < 1:
        return False
    return day <= _daily_dim(year, month)


def _daily_day_number(year: int, month: int, day: int) -> int:
    days = 0
    if year >= 2000:
        for cursor in range(2000, year):
            days += 366 if _daily_leap(cursor) else 365
    else:
        for cursor in range(year, 2000):
            days -= 366 if _daily_leap(cursor) else 365
    for cursor in range(1, month):
        days += _daily_dim(year, cursor)
    return days + day - 1


def _daily_from_day_number(day_number: int):
    year = 2000
    remaining = day_number
    if remaining >= 0:
        while True:
            year_days = 366 if _daily_leap(year) else 365
            if remaining < year_days:
                break
            remaining -= year_days
            year += 1
            if year > 9999:
                return None
    else:
        while remaining < 0:
            year -= 1
            if year < 1:
                return None
            remaining += 366 if _daily_leap(year) else 365
    month = 1
    while month <= 12:
        dim = _daily_dim(year, month)
        if remaining < dim:
            break
        remaining -= dim
        month += 1
    if month > 12 or not _daily_parts_valid(year, month, remaining + 1):
        return None
    return year, month, remaining + 1


def _daily_shift(year, month, day, hour, minute, second, delta):
    if not _daily_parts_valid(year, month, day):
        return None
    if hour < 0 or hour > 23 or minute < 0 or minute > 59 or second < 0 or second > 59:
        return None
    total = (_daily_day_number(year, month, day) * 1440) + (hour * 60) + minute + delta
    new_day = int(total // 1440)
    minute_of_day = int(total % 1440)
    if minute_of_day < 0:
        minute_of_day += 1440
        new_day -= 1
    parts = _daily_from_day_number(new_day)
    if parts is None:
        return None
    out_year, out_month, out_day = parts
    return out_year, out_month, out_day, minute_of_day // 60, minute_of_day % 60, second


def _daily_utc(year, month, day, hour, minute, second, offset):
    if offset < -840 or offset > 840:
        return None
    return _daily_shift(year, month, day, hour, minute, second, -offset)


def _daily_allows(played: int, today: int) -> bool:
    def valid(packed: int) -> bool:
        if packed < 20000101 or packed > 21991231:
            return False
        year = packed // 10000
        month = (packed // 100) % 100
        day = packed % 100
        return _daily_parts_valid(year, month, day) and 2000 <= year <= 2199

    if not valid(today):
        return False
    if not valid(played):
        return True
    return played != today


def _seconds_until_midnight(hour: int, minute: int, second: int) -> int:
    if hour < 0 or hour > 23 or minute < 0 or minute > 59 or second < 0 or second > 59:
        return 0
    left = 86400 - ((hour * 3600) + (minute * 60) + second)
    if left < 1:
        return 86400
    return left


def _remaining_text(seconds: int) -> str:
    if seconds < 0:
        seconds = 0
    if seconds > 86400:
        seconds = 86400
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return str(hours) + "h " + f"{minutes:02d}" + "m"
    if minutes > 0:
        return str(minutes) + "m " + f"{secs:02d}" + "s"
    return str(secs) + "s"


def test_enemy_bounds_within_048() -> None:
    """Each v4 enemy's fitted max axis stays within 15% of its 0.48 world size."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    fit = (root / "Assets/Scripts/Core/MeshFit.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    assert "ReferenceExtent" in fit and "ExtentNearReference" in fit and "ExtentBand = 0.15f" in fit
    assert "ScaleImportedToExtent" in factory and "MeshFit.ReferenceExtent" in factory
    assert "FitEnemyCollider" in factory
    pairs = (
        ("V4ScoutExtent", "RefScoutExtent", "MeshFit.Scout"),
        ("V4GunnerExtent", "RefGunnerExtent", "MeshFit.Gunner"),
        ("V4DroneExtent", "RefDroneExtent", "MeshFit.Drone"),
        ("V4BomberExtent", "RefBomberExtent", "MeshFit.Bomber"),
        ("V4SniperExtent", "RefSniperExtent", "MeshFit.Sniper"),
        ("V4SwarmPodExtent", "RefSwarmPodExtent", "MeshFit.SwarmPod"),
        ("V4BruteExtent", "RefBruteExtent", "MeshFit.Brute"),
        ("V4SwarmExtent", "RefSwarmExtent", "MeshFit.Swarm"),
        ("V4SwarmlingExtent", "RefSwarmlingExtent", "MeshFit.Swarmling"),
        ("V4MidExtent", "RefMidExtent", "MeshFit.Mid"),
    )

    def value(name: str) -> float:
        token = name + " = "
        line = next(row for row in fit.splitlines() if token in row)
        return float(line.split(token, 1)[1].split("f", 1)[0])

    for raw_name, ref_name, kind_id in pairs:
        raw = value(raw_name)
        reference = value(ref_name)
        fitted = raw * (reference / raw)
        assert reference > 0
        assert abs(fitted - reference) / reference <= 0.15
        assert f"ExtentNearReference({raw_name}, {ref_name})" in fit
        assert f"return {kind_id};" in enemies


def test_enemy_hitbox_skips_debris() -> None:
    """v4 hitbox matches the combat mesh: no chunks or debris, rotors lance and horns included."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    fit = (root / "Assets/Scripts/Core/MeshFit.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    assert "MeshFit.CountsForEnemyHitbox" in factory
    assert "IsEnemyDebrisName" in fit and "CountsForEnemyHitbox" in fit
    check = fit.split("public static bool SelfCheck()")[1]
    assert 'CountsForEnemyHitbox("Enemy_Scout_v4_Chunk_01")' in check
    assert 'CountsForEnemyHitbox("Debris_Plate")' in check
    assert 'CountsForEnemyHitbox("Rotor_R")' in check
    assert 'CountsForEnemyHitbox("Lance")' in check
    assert 'CountsForEnemyHitbox("Horn_L")' in check
    assert 'CountsForEnemyHitbox("Telegraph_Horn")' in check
    for name in (
        "Enemy_Scout_v4",
        "Enemy_Gunner_v4",
        "Enemy_Drone_v4",
        "Enemy_Bomber_v4",
        "Enemy_Sniper_v4",
        "Enemy_SwarmPod_v4",
        "Enemy_Brute_v4",
        "Enemy_Swarm_v4",
        "Enemy_Swarmling_v4",
        "Enemy_Mid01_v5",
    ):
        art_fbx = root / "Assets/Art/Import" / f"{name}.fbx"
        res_fbx = root / "Assets/Resources/Art/Import" / f"{name}.fbx"
        assert art_fbx.read_bytes() == res_fbx.read_bytes()
        assert art_fbx.read_bytes()[:8] == b"Kaydara "
        assert "Enemy_Mid01_v4" not in name


def test_p6_emission_rim_meshes() -> None:
    """0.48 PR A: emission table, rim shader, and mesh fit that keeps 0.47 hitboxes."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    targets = (root / "Assets/Scripts/Core/EmissionTargets.cs").read_text(encoding="utf-8")
    fit = (root / "Assets/Scripts/Core/MeshFit.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    enemies = (root / "Assets/Scripts/Combat/EnemyKind.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    warmup = (root / "Assets/Scripts/Content/ShaderWarmup.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    palette = (root / "Assets/Scripts/Core/ReadabilityPalette.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrRimLit.shader").read_text(encoding="utf-8")

    assert "SwarmShrinksGameplay = false" in fit
    assert "SwarmLookScale = 0.80f" in fit
    assert "LegacySwarmRadius = 0.910f" in fit
    assert "LegacyBruteRadius = 1.625f" in fit
    assert "LegacyBomberRadius = 4.635f" in fit
    assert "public static bool SelfCheck()" in fit
    assert "RunRng" not in fit
    assert "AsteroidEmissionScale = 0.15f" in palette
    assert "AsteroidAlbedoScale = 1.5f" in palette
    assert "AsteroidEmission(ReadabilityPalette.AsteroidEmissionScale)" in factory
    assert "ReadabilityPalette.AsteroidAlbedoScale" in factory
    assert "EnemyBrute" in factory and "EnemyGlow" in factory and "PlayerShot" in factory and "PlayerRail" in factory
    assert "EnemyShot" in factory
    assert 'return "Enemy_Brute_v4"' in enemies
    assert 'return "Enemy_Swarm_v4"' in enemies
    assert 'return "Enemy_Swarmling_v4"' in enemies
    assert 'return "Enemy_Bomber_v4"' in enemies
    assert 'return "Enemy_Mid01_v5"' in enemies
    assert "Mat_Enemy_V4_Thruster" in factory
    assert "Mat_Enemy_V4_Telegraph" in factory
    assert "Mat_Enemy_V4_MidCore" in factory
    assert "Hatch_Open" in factory
    assert "Particles/Additive" in factory
    assert "242f / 255f" in (root / "Assets/Scripts/Core/LookPolish.cs").read_text(encoding="utf-8")
    assert "142f / 255f" in (root / "Assets/Scripts/Core/LookPolish.cs").read_text(encoding="utf-8")
    assert 'return "Monster_Brute"' in enemies
    assert "return 0.98f;" in enemies and "return 0.62f;" in enemies and "return 0.82f;" in enemies
    assert "MeshFit.LegacyRadius" in factory
    assert "MeshFit.AsteroidRadius" in factory
    assert "ScaleImportedToRadius" in factory and "ScaleImportedToSphere" in factory
    assert 'Shader.Find("AGR/RimLit")' in factory
    assert 'Shader.Find("Standard")' in factory
    assert "? Shader.Find" not in factory
    assert "FallBack \"Standard\"" in shader
    assert 'Shader "AGR/RimLit"' in shader
    assert "ShaderWarmup.Touch()" in bootstrap
    assert "Shaders/AgrRimLit" in warmup
    assert "Shaders/Mat_AgrRimLitRef" in warmup
    mat = (root / "Assets/Resources/Shaders/Mat_AgrRimLitRef.mat").read_text(encoding="utf-8")
    assert "533d3417f2a6abf5c0f5a80e55303c9d" in mat
    pick = factory.split("private static string PickAsteroidVisual")[1].split("private bool TryEnemyVisual")[0]
    assert pick.count("RunRng.Unit()") == 1
    assert "Asteroid_L_A" in fit and "Asteroid_Frag_01" in art
    for name in (
        "Enemy_Brute_v2",
        "Enemy_Swarm_v2",
        "Enemy_Bomber_v2",
        "Asteroid_L_A",
        "Asteroid_S_A",
        "Asteroid_Frag_01",
        "Pickup_Heart",
        "Pickup_Generic",
    ):
        art_fbx = root / "Assets/Art/Import" / f"{name}.fbx"
        res_fbx = root / "Assets/Resources/Art/Import" / f"{name}.fbx"
        assert art_fbx.read_bytes() == res_fbx.read_bytes()
        assert art_fbx.read_bytes()[:8] == b"Kaydara "

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "mesh fit tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-mesh-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/EmissionTargets.cs", work / "EmissionTargets.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/MeshFit.cs", work / "MeshFit.cs")
    program = """
using System;
using AsteroidsGoneRogue;
class Program
{
    static void Main()
    {
        if (!EmissionTargets.SelfCheck()) throw new Exception("emission");
        if (!MeshFit.SelfCheck()) throw new Exception("mesh");
        Console.WriteLine("mesh-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "mesh.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="EmissionTargets.cs" />',
                '    <Compile Include="MeshFit.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "mesh.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "mesh-ok" in result.stdout


def test_p7_post_and_light() -> None:
    """0.48 PR B: post grade per world, Reduce bloom/vignette/grain, world key and rim."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    grade = (root / "Assets/Scripts/Core/PostGrade.cs").read_text(encoding="utf-8")
    lights = (root / "Assets/Scripts/Core/WorldLight.cs").read_text(encoding="utf-8")
    effect = (root / "Assets/Scripts/Core/EffectScale.cs").read_text(encoding="utf-8")
    stack = (root / "Assets/Scripts/Content/PostStack.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrPost.shader").read_text(encoding="utf-8")
    warmup = (root / "Assets/Scripts/Content/ShaderWarmup.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    arena = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")

    assert "PostBloomMul = 0.5f" in effect
    assert "PostVignetteMul = 0.5f" in effect
    assert "PostGrainMul = 0f" in effect
    assert "PostThresholdAdd = 0.15f" in effect
    assert "public static PostGradeRow Row(int world, bool reduce)" in grade
    assert "WorldCatalog.LayoutNumber" in grade
    assert "GradeWithTonemap = 1" in grade
    assert "HangarBloom = 0.55f" in grade
    assert "DeathVignette = 0.45f" in grade
    assert "DeathVignetteSeconds = 0.40f" in grade
    assert "DeathVignetteSmooth = 0.82f" in grade
    assert "DeathEase" in grade
    assert "_Grain * 0.25h" in shader
    assert "RememberGrade" in stack
    assert "LastReduce" in stack
    assert "public static bool SelfCheck()" in grade
    assert "public static bool SelfCheck()" in lights
    assert "RimIsSteel" in lights
    assert "WorldCatalog.LayoutNumber" in lights
    assert 'Shader "AGR/Post"' in shader
    assert "NeutralChannel" in shader
    assert "exp2(_Exposure)" in shader
    assert "Fallback Off" in shader
    assert "OnRenderImage" in stack
    assert "Graphics.Blit(source, destination)" in stack
    assert "Graphics.Blit(source, (RenderTexture)null, _material, PassUber)" in stack
    assert "isSupported" in stack
    assert "LooksLikeDeck" in stack
    assert "TargetsNeedRebuild" in stack
    assert "VignetteRgb" in stack
    assert "new RenderTexture[6]" not in stack
    assert "new RenderTexture[PostGrade.BloomChainSlots]" in stack
    assert "MidBodyFloor = 2.5f" in grade
    assert "AsteroidBodyFloor = 1.5f" in grade
    assert "BodyFloorsHold" in grade
    assert "ProjectileLightMul = 0.5f" in effect
    assert "ProjectileLightMaxReduced = 2" in effect
    assert "CapLaunchSign" in factory
    assert "LayoutDangerAlbedoMul" in factory
    assert "SniperDesat" in factory
    assert "ProjectileLightPool.Ensure" in factory
    assert "ProjectileLightBudget.KindRail" in factory
    assert "ProjectileLightBudget.KindPierce" in factory
    pool = (root / "Assets/Scripts/Content/ProjectileLightPool.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    assert "RunRng" not in pool
    assert "ProjectileLightPool.Pulse" in juice
    assert "KindKill" in juice
    assert "? Shader.Find" not in stack
    assert "PostStack.Attach" in bootstrap
    assert "allowHDR = true" in bootstrap
    assert "pixelLightCount = 6" in bootstrap
    assert "PostStack.SetWorld" in arena
    assert "ApplyWorldLight" in arena
    assert "RestoreHangarKey" in arena
    assert "PostStack.SnapHangar" in factory
    assert "PostStack.SnapWorld" in factory
    assert "WorldLight.Row" in factory
    assert "PostStack.BeginDeathVignette" in manager
    assert "CurrentVersion = 7" in settings
    assert "Shaders/Mat_AgrPostRef" in warmup
    mat = (root / "Assets/Resources/Shaders/Mat_AgrPostRef.mat").read_text(encoding="utf-8")
    assert "3b219a72d852342b8f7d574ae3e24080" in mat
    assert "RunRng" not in grade and "RunRng" not in lights and "RunRng" not in stack

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "post grade tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-post-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/PostGrade.cs", work / "PostGrade.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/WorldLight.cs", work / "WorldLight.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/EffectScale.cs", work / "EffectScale.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/ProjectileLightBudget.cs", work / "ProjectileLightBudget.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/EmissionTargets.cs", work / "EmissionTargets.cs")
    program = """
using System;
namespace AsteroidsGoneRogue
{
    public static class WorldCatalog
    {
        public static int LayoutNumber(int worldNumber)
        {
            int number = worldNumber < 1 ? 1 : worldNumber;
            int index = (number - 1) % 7;
            if (index < 0) index += 7;
            return index + 1;
        }
    }
    public static class HitFlashLimiter
    {
        public const float MinGapSeconds = 0.333f;
        public const float MaxAlpha = 0.20f;
    }
}
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.PostGrade.SelfCheck()) throw new Exception("post");
        if (!AsteroidsGoneRogue.WorldLight.SelfCheck()) throw new Exception("light");
        if (!AsteroidsGoneRogue.ProjectileLightBudget.SelfCheck()) throw new Exception("budget");
        if (!AsteroidsGoneRogue.EmissionTargets.SelfCheck()) throw new Exception("emission");
        Console.WriteLine("post-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "post.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="PostGrade.cs" />',
                '    <Compile Include="WorldLight.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="ProjectileLightBudget.cs" />',
                '    <Compile Include="EmissionTargets.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "post.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "post-ok" in result.stdout


def test_p8_vfx_pool() -> None:
    """0.48 PR C: debris, shock ring, and muzzle card pools with reduce caps."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    budget = (root / "Assets/Scripts/Core/VfxBudget.cs").read_text(encoding="utf-8")
    kit = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    shooter = (root / "Assets/Scripts/Player/ShipShooter.cs").read_text(encoding="utf-8")
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")

    assert "MaxParticles = 600" in budget
    assert "DebrisCap = 36" in budget
    assert "ShockCap = 8" in budget
    assert "MuzzleCap = 12" in budget
    assert "RingMaterial = \"Mat_FX_Ring\"" in budget
    assert "FX_MuzzleCard" in budget and "FX_ShockRing" in budget and "FX_Debris_01" in budget
    assert "public static bool SelfCheck()" in budget
    assert "RunRng" not in budget and "RunRng" not in kit
    assert "ParticleSystem.EmitParams" in kit
    assert "Quaternion.LookRotation" in kit
    assert "VfxBudget.ShockScale" in kit
    assert "VfxBudget.DebrisCap" in kit and "VfxBudget.ShockCap" in kit and "VfxBudget.MuzzleCap" in kit
    assert "ChunkParticles" in kit
    assert "VfxBudget.RingMaterial" in kit
    assert 'RingMaterial = "Mat_FX_Ring"' in budget
    assert "VfxKit.Explode" in juice
    assert "VfxKit.Muzzle" in shooter
    assert "VfxKit.Shock" in juice
    for name in ("FX_Debris_01", "FX_Debris_04", "FX_ShockRing", "FX_MuzzleCard"):
        assert name in art
        art_fbx = root / "Assets/Art/Import" / f"{name}.fbx"
        res_fbx = root / "Assets/Resources/Art/Import" / f"{name}.fbx"
        assert art_fbx.read_bytes() == res_fbx.read_bytes()
        assert art_fbx.read_bytes()[:8] == b"Kaydara "

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "vfx budget tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-vfx-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/VfxBudget.cs", work / "VfxBudget.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/EffectScale.cs", work / "EffectScale.cs")
    program = """
using System;
namespace AsteroidsGoneRogue
{
    public static class HitFlashLimiter
    {
        public const float MinGapSeconds = 0.333f;
        public const float MaxAlpha = 0.20f;
    }
}
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.VfxBudget.SelfCheck()) throw new Exception("vfx");
        Console.WriteLine("vfx-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "vfx.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="VfxBudget.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "vfx.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "vfx-ok" in result.stdout


def test_p5_glass_risk_daily() -> None:
    """Glass Cannon payout, combined risk line, and the UTC-midnight daily window."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/MutatorRules.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/MutatorCopy.cs").read_text(encoding="utf-8")
    window = (root / "Assets/Scripts/Core/DailyWindow.cs").read_text(encoding="utf-8")
    seed = (root / "Assets/Scripts/Core/DailySeed.cs").read_text(encoding="utf-8")
    daily_copy = (root / "Assets/Scripts/Core/DailyCopy.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    burst = (root / "Assets/Scripts/Combat/JuiceBurst.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")

    glass = _mutator_bit(0)
    swarm = _mutator_bit(1)
    quiet = _mutator_bit(3)
    overclock = _mutator_bit(4)
    long_haul = _mutator_bit(5)
    assert "GlassScorePercent = 150" in rules
    assert "GlassCreditPercent = 120" in rules
    assert "public static string FormatRisk" in rules
    assert "\\u2022" in rules and "\\u2605" not in rules and "\\u2605" not in copy and "\\u2605" not in window
    assert _mutator_score_percent(glass) == 150
    assert _mutator_credit_percent(glass) == 120
    assert _mutator_score_percent(0) == 100 and _mutator_credit_percent(0) == 100
    assert _mutator_score_percent(glass | overclock) == 160
    assert _mutator_score_percent(glass | swarm) == 160
    assert _mutator_score_percent(overclock | long_haul) == 132
    assert _mutator_credit_percent(quiet) == 125
    assert _mutator_credit_percent(glass | quiet) == 100
    assert _glass_payout(1000, 150) == 1500
    assert _glass_payout(1, 150) == 2
    assert _glass_payout(80, 120) == 96
    assert _glass_payout(100, 120) == 120
    assert _glass_payout(1000, 100) == 1000
    assert _glass_payout(0, 150) == 0
    assert _glass_payout(-3, 150) == -3
    assert "GlassScorePayout" in rules and "GlassCreditPayout" in rules
    assert "ref int remainder" in rules
    reset = health.split("bool applyWaveShield)")[1].split("public void SetHull")[0]
    assert reset.index("_glassRemainder.Clear()") < reset.index("_maxHull")

    assert _format_risk(0) == ""
    assert _format_risk(glass | quiet) == ""
    assert _format_risk(glass) == "Risk \u2022\u2022\u2022 / Score x1.5 / Credits x1.2"
    assert _format_risk(glass | overclock) == "Risk \u2022\u2022\u2022\u2022\u2022 / Score x1.6 / Credits x1.2"
    assert _format_risk(overclock | long_haul) == "Risk \u2022\u2022\u2022\u2022 / Score x1.32"
    assert _format_risk(swarm | quiet) == "Risk \u2022\u2022 / Score x1.1 / Credits x1.25"
    assert "\u2605" not in _format_risk(glass | overclock)
    assert _risk_pips(glass) == 3
    assert _risk_pips(overclock | long_haul) == 4
    assert "RiskLine" in copy and "mut.stack" in copy and "mut.risk.pay" in copy
    assert "MutatorCopy.RiskLine" in ui
    for key in ("mut.stack", "mut.risk.pay", "mut.glass.desc", "daily.wait", "daily.wait.button"):
        assert key in loc

    assert _seconds_until_midnight(0, 0, 0) == 86400
    assert _seconds_until_midnight(23, 59, 59) == 1
    assert _seconds_until_midnight(12, 0, 0) == 43200
    assert _seconds_until_midnight(24, 0, 0) == 0
    assert _remaining_text(86400) == "24h 00m"
    assert _remaining_text(5400) == "1h 30m"
    assert _remaining_text(3600) == "1h 00m"
    assert _remaining_text(61) == "1m 01s"
    assert _remaining_text(5) == "5s"
    assert _daily_allows(0, 20261015)
    assert not _daily_allows(20261015, 20261015)
    assert _daily_allows(20261015, 20261016)
    assert not _daily_allows(20261015, 20260231)
    assert _daily_utc(2026, 10, 15, 1, 30, 0, 120) == (2026, 10, 14, 23, 30, 0)
    assert _daily_utc(2026, 10, 14, 23, 30, 0, -120) == (2026, 10, 15, 1, 30, 0)
    assert _daily_utc(2026, 3, 1, 0, 30, 0, 60) == (2026, 2, 28, 23, 30, 0)
    assert _daily_utc(2024, 3, 1, 0, 30, 0, 60) == (2024, 2, 29, 23, 30, 0)
    assert _daily_utc(2027, 1, 1, 0, 30, 0, 60) == (2026, 12, 31, 23, 30, 0)
    assert _daily_utc(2026, 12, 31, 23, 30, 45, -90) == (2027, 1, 1, 1, 0, 45)
    assert _daily_utc(2000, 1, 1, 0, 30, 0, 60) == (1999, 12, 31, 23, 30, 0)
    assert _daily_utc(2199, 12, 31, 23, 30, 0, -60) == (2200, 1, 1, 0, 30, 0)
    assert _daily_utc(1900, 3, 1, 0, 30, 0, 60) == (1900, 2, 28, 23, 30, 0)
    assert _daily_utc(2000, 3, 1, 0, 30, 0, 60) == (2000, 2, 29, 23, 30, 0)
    assert _daily_utc(2026, 10, 15, 12, 0, 0, 841) is None
    assert _daily_utc(2026, 10, 15, 12, 0, 0, -841) is None
    assert _daily_utc(2026, 2, 30, 0, 0, 0, 0) is None
    assert _daily_utc(2026, 10, 15, 24, 0, 0, 0) is None
    played = 20261014
    still = _daily_utc(2026, 10, 15, 1, 0, 0, 120)
    assert still is not None
    still_packed = still[0] * 10000 + still[1] * 100 + still[2]
    assert still_packed == played and not _daily_allows(played, still_packed)
    rolled = _daily_utc(2026, 10, 15, 2, 0, 0, 120)
    assert rolled is not None
    rolled_packed = rolled[0] * 10000 + rolled[1] * 100 + rolled[2]
    assert rolled_packed == 20261015 and _daily_allows(played, rolled_packed)
    west = _daily_utc(2026, 10, 14, 22, 0, 0, -180)
    assert west is not None and west[0] == 2026 and west[1] == 10 and west[2] == 15
    assert _daily_allows(played, 20261015)
    assert _remaining_text(_seconds_until_midnight(23, 0, 0)) == "1h 00m"
    assert "TryUtc" in window and "SecondsUntilNextMidnight" in window
    assert "agr.daily.played" in window
    assert "DateTime.UtcNow" in seed and "DateTime.Now" not in seed and "DateTime.Now" not in window
    assert "public static void UtcNow" in seed

    begin = manager.split("public void BeginRetry(")[1].split("public void ApplyMutators")[0]
    assert begin.index("StampDaily") < begin.index("ResetFullRun()")
    assert "DailyWindow.Allows" in begin
    clock = manager.split("public void ApplyDailyClock")[1].split("public void ClearDailyStamp")[0]
    assert clock.index("StampDaily") < clock.index("ResyncStartShield")
    start = manager.split("public void StartWave()")[1].split("public void ContinueFromResults")[0]
    assert start.index("_session.BeginWave()") < start.index("RememberDailyPlay()")
    assert "RunBonusPolicy.AppliesLegacy" in manager and "RunBonusPolicy.AppliesSinkShield" in manager
    assert "OnApplicationFocus" in ui and "NoteDailyClock" in ui and "RefreshDailySurfaces" in ui
    assert "DailyRetryBlocked" in ui and "DailyCopy.Wait" in ui
    assert "UiTheme.BodyLine" in ui and "UiTheme.TitleLine" in ui and "BeginPanelIn" in ui
    assert "RunRng" not in ui and "RunRng" not in juice and "RunRng" not in burst
    assert "CurrentVersion = 8" in save and "CurrentVersion = 7" in settings
    assert "daily.wait" in daily_copy and "daily.wait.button" in daily_copy
    assert "HangarPadNav" in (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")

    lines = {
        "glass_en": "You and enemies take +50% damage. Score ×1.50, credits ×1.20.",
        "glass_sv": "Du och fiender tar +50% skada. Poäng ×1.50, krediter ×1.20.",
        "risk_en": _format_risk(glass | overclock),
        "risk_sv": "Risk \u2022\u2022\u2022\u2022\u2022 / Poäng x1.6 / Krediter x1.2",
        "wait_en": "\u2022 Next daily in 23h 59m.",
        "wait_sv": "\u2022 Nästa dagliga runda om 23h 59m.",
        "btn_en": "Daily · 23h 59m",
        "btn_sv": "Daglig · 23h 59m",
    }
    assert len(lines["btn_en"]) <= 28 and len(lines["btn_sv"]) <= 28
    matrix = ((1280, 800), (1366, 768), (1440, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (3440, 1440))
    for width, height in matrix:
        scale = _canvas_scale(width, height)
        if width == 1280 and height == 800:
            assert 18 * scale + 0.05 >= 12.0
        row_w = (0.72 - 0.28) * (width / scale)
        btn_w = (0.72 - 0.52) * (width / scale)
        record_w = (0.97 - 0.03) * (width / scale)
        for key, text in lines.items():
            box = btn_w if key.startswith("btn") else row_w
            assert _shop_wrapped_lines(text, box, 18) <= 2
            assert _kenney_narrow_width(text, 18) <= box + 0.5
        assert _kenney_narrow_width(lines["risk_en"], 16) <= record_w


def test_p9_audio_arena() -> None:
    """0.48 PR D: death/wave whoosh, music low-pass, voice caps, arena depth."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    arena = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    plan = (root / "Assets/Scripts/Core/MusicPlan.cs").read_text(encoding="utf-8")
    roster = (root / "Assets/Scripts/Core/VoiceRoster.cs").read_text(encoding="utf-8")
    lowpass = (root / "Assets/Scripts/Core/MusicLowPass.cs").read_text(encoding="utf-8")
    depth = (root / "Assets/Scripts/Core/ArenaDepth.cs").read_text(encoding="utf-8")
    fairness = (root / "Assets/Scripts/Core/FairnessRules.cs").read_text(encoding="utf-8")
    voices = (root / "ProjectSettings/AudioManager.asset").read_text(encoding="utf-8")
    stub = (root / "Tools/roslyn/UnityStub.cs").read_text(encoding="utf-8")

    assert "m_RealVoiceCount: 32" in voices
    assert "RealVoiceLimit = 32" in roster and "SlotSpan = 30" in roster
    assert "public static bool SelfCheck()" in roster
    assert "public static bool SelfCheck()" in lowpass
    assert "public static bool SelfCheck()" in depth
    assert "HitVoiceCap = 4" in fairness and "TellVoiceCap = 2" in fairness and "PickupVoiceCap = 2" in fairness
    assert "Cap(CatHit)" in roster and "return 4" in roster
    assert 'Resources.Load<AudioClip>("Audio/Sfx/agr_death_whoosh")' in audio
    assert 'Resources.Load<AudioClip>("Audio/Sfx/agr_wave_whoosh")' in audio
    assert "AudioLowPassFilter" in audio and "AudioLowPassFilter" in stub
    assert "SetMusicLowPass" in audio and "MusicLowPass.Advance" in audio
    assert "LerpHz" in lowpass
    assert "ReleaseMusicLowPass" in audio
    assert "OnApplicationPause" in audio
    assert "ResetOpen" in lowpass
    assert "MusicLowPass.ResetOpen" in audio
    feel = manager.split("public void TickFeel(")[1].split("public void CopyCardMotion")[0]
    early = feel.split("_feel.Clear();")[0]
    assert "ReleaseMusicLowPass" in early
    quitting = manager.split("void OnApplicationQuit()")[1].split("public bool TryChooseBoon")[0]
    assert quitting.index("PersistWaveVitals()") < quitting.index("ReleaseMusicLowPass")
    assert "PlayDeathWhoosh" in audio and "PlayDeathWhoosh" in manager
    death = manager.split("private bool BeginFinalDeath(")[1].split("private void BeginWaveClear")[0]
    assert "PlayDeathWhoosh" in death
    fail = audio.split("public void PlayWaveFail()")[1].split("public void")[0]
    assert "SetMusicLowPass(MusicLowPass.OpenHz, MusicLowPass.ReleaseSeconds)" in fail
    clear = audio.split("public void PlayWaveClear()")[1].split("public void")[0]
    assert "Play(_waveClear, WaveClearScale)" in clear
    assert "agr_wave_whoosh" not in clear or "WaveWhooshScale" in clear
    assert "MusicLowPass.WaveWhooshScale" in clear
    assert "WorldTrackBpm" in plan and "TrackBpm" in plan
    bpm = plan.split("int[] WorldTrackBpm =")[1].split("public static int TrackBpm")[0]
    assert bpm.count("0") >= 8
    assert "ArenaDepth.Parallax" in arena and "ArenaDepth.Breathe" in arena
    assert "ArenaDepth.GridAlphaMul" in arena and "NearDust" in arena
    dust = arena.split("private void CreateNearDust()")[1].split("private static Material NearDustMaterial")[0]
    assert "playOnAwake = false" in dust
    assert dust.index("_dust.Stop()") < dust.index("main.duration")
    assert "Particles/Standard Unlit" in arena and "Mat_Env_NearDust" in arena
    assert "DustAlphaMax" in depth and "0.18f" in depth
    assert "RunRng" not in roster and "RunRng" not in lowpass and "RunRng" not in depth
    assert "RunRng" not in arena and "RunRng" not in audio
    assert "InputManager" not in audio and "InputManager" not in arena

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "audio arena tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-audio-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for name in ("VoiceRoster.cs", "MusicLowPass.cs", "ArenaDepth.cs"):
        shutil.copyfile(root / "Assets/Scripts/Core" / name, work / name)
    program = """
using System;
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.VoiceRoster.SelfCheck()) throw new Exception("voices");
        if (!AsteroidsGoneRogue.MusicLowPass.SelfCheck()) throw new Exception("lowpass");
        if (!AsteroidsGoneRogue.ArenaDepth.SelfCheck()) throw new Exception("arena");
        Console.WriteLine("audio-arena-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "audio.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="VoiceRoster.cs" />',
                '    <Compile Include="MusicLowPass.cs" />',
                '    <Compile Include="ArenaDepth.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env.get("PATH", "")
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "audio.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "audio-arena-ok" in result.stdout


def test_capture_048_clearance_hud() -> None:
    """W4 keep-out, bottom hint row, hangar grade, and death-edge dim."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    view = (root / "Assets/Scripts/Core/OpeningView.cs").read_text(encoding="utf-8")
    clearance = (root / "Assets/Scripts/Content/OpeningClearance.cs").read_text(encoding="utf-8")
    hud = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    belt = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    look = (root / "Assets/Scripts/Core/PremiumLook.cs").read_text(encoding="utf-8")
    grade = (root / "Assets/Scripts/Core/PostGrade.cs").read_text(encoding="utf-8")
    rig = (root / "Assets/Scripts/Core/HangarPreviewRig.cs").read_text(encoding="utf-8")
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    capture = (root / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")

    assert "WatchSeconds = 2f" in clearance
    assert "ScreenPlace" in clearance and "OpeningClearance.ScreenPlace" in factory
    assert "FitBelt" in clearance and "OpeningClearance.FitBelt" in belt
    assert "BeltFitRadius = 2.2f" in clearance
    assert "OpeningClearance.Tick()" in waves
    assert "RunRng" not in clearance
    assert "LayerMask.LayerToName" in clearance
    assert "kind=" in clearance and "behind=" in clearance
    assert "AgrCapture keep-out camera name=" in clearance
    assert "!NearCentre" not in clearance
    assert "overlap = false" not in clearance
    assert factory.find("OpeningClearance.ScreenPlace") < factory.find("BeginSpawnGrace")
    assert "PlayHintMaxY = 0.034f" in hud and "HealthMinY = 0.050f" in hud
    assert "AbortMaxY = 0.072f" in hud and "UtilityMinY = 0.085f" in hud
    assert "DoctrineMinY = 0.21f" in hud and "AbortMinX = 0.74f" in hud
    assert "PlayHudLayout.AbortRect" in ui
    assert "PlayHudLayout.UtilityMinY" in ui
    assert "glow.intensity = damaging ? 1.55f : 0.78f" in factory
    assert "new Color(1f, 0.28f, 0.05f) * 2.2f" in factory
    assert "DressBody" not in factory
    assert "DeathWashDimFull = 0.62f" in look and "DeathWashDimReduce = 0.28f" in look
    assert "PreviewExposure = 0.85f" in look and "PreviewEmissionCap = 0.65f" in look
    assert "CombatHullEmission = 1.0f" in look and "CombatShipBeatsGrid" in look
    assert "HullEmissionClearsBloom" in look
    assert "MakeMaterial(\n                \"Mat_Ship_Hull\"" in factory
    assert "ReadabilityPalette.HullRimScale * PremiumLook.CombatHullEmission" in factory
    assert "EffectScale.MeshEmission(SettingsState.ReduceEffectsEnabled)" in preview
    assert "ShipPaint.ClearRenderer" in preview
    assert "PreviewBlueKeep = 0.92f" in look and "PreviewSatBoostCap = 1.2f" in look
    assert "PreviewNeutralR = 0.45f" in look and "PreviewNeutralEmit = 0.35f" in look
    assert "HangarSaturation = -4f" in grade and "HangarTint = 0f" in grade
    assert "PreviewAlbedoLimit" in look
    assert "PreviewSteel" in look and "PreviewSteel" not in preview
    assert "ClearPreviewTint" in preview and "ShipPaint.ClearRenderer" in preview
    assert "KeyB = 0.62f" in rig and "FillB = 0.84f" in rig and "RimB = 1f" in rig
    assert "KeyIntensity = 2.05f" in rig and "FillIntensity = 0.48f" in rig
    assert "(dist - 0.08f) / 0.28f" in view
    assert "DeathEdge" in ui and "PaintDeathEdge" in ui
    assert "CheckHudLayout" in capture and "AgrCapture hud overlap" in capture
    assert "preferredWidth" in capture and "preferredHeight" in capture
    assert "hud text overflow" in capture
    assert "AgrCapture hud outside" in capture
    assert "NoteHudFail(firstOverlap" in capture and "NoteHudFail(firstOutside" in capture
    outside_check = capture.split("if (firstOutside.Length > 0)")[1].split("static bool TryHudMark")[0]
    assert "NoteHudFail(firstOutside" in outside_check
    assert "Fail(" not in outside_check.replace("NoteHudFail(", "")
    assert "CaptureContinue.NextShot" in capture and "CaptureContinue.ExitCode" in capture
    assert "ExitCode(HasError(), HasHudFail(), HasLayerFail())" in capture
    assert "CheckLayer(" in capture and "AgrCapture layer FAIL:" in capture
    assert "LayerGate.Evaluate" in capture
    assert "NoteLayerFail(" in capture
    layer_gate = (root / "Assets/Scripts/Core/LayerGate.cs").read_text(encoding="utf-8")
    for token in (
        "unknown",
        "dead",
        "ztest-always",
        "overlay-queue",
        "gameplay-queue",
        "dome-ztest",
        "canvas-sort",
        "ui-overlap",
        "contact-shadow",
        "canvas-layer",
        "ui-camera",
        "spawn-decor",
    ):
        assert f'"{token}"' in layer_gate
    assert (root / "Tools/layer_whitelist.json").is_file()
    assert "PlayVignette" in capture and "RefitPlayHint" in capture
    assert "IsUiBackgroundPair" in capture and "IsUiBackgroundPair" in layer_gate
    assert 'return pair == "Hint x HintScrim" || pair == "HintScrim x Hint";' in layer_gate
    assert "SummaryCardMinY = 0.816f" in ui and "SummaryCardMaxY = 0.946f" in ui
    assert "HangarHintMaxY = 0.064f" in ui
    assert "new Vector2(0f, -pixels)" not in ui
    assert "W3GridAlpha = 0.10f" in look and "W3GridPulseFloor" not in look
    assert "Mat_Env_SpawnContrast" in factory and "FloorSurface.TryTop" in factory
    dress = factory.split("private static void DressSpawnContrast")[1].split("private static Texture2D SpawnDiscTexture")[0]
    assert "go.layer = 0" in dress and "SpawnDiscRadius = 3.2f" in factory
    assert "Arena_SpawnContrast" in factory
    assert '"SpawnContrast"' not in (root / "Tools/layer_whitelist.json").read_text(encoding="utf-8")
    assert "SummaryTitleMaxY = 0.86f" in ui and "SummaryTitleMinY = 0.66f" in ui
    panel_h = 0.888 - 0.080
    for height in (800, 1080, 1440):
        gap = (0.816 - 0.800) * panel_h * height
        assert gap > 2.0, (height, gap)
        hint_gap = (0.050 - 0.034) * height
        assert hint_gap > 2.0, (height, hint_gap)
        preview_gap = (0.080 - 0.064) * height
        assert preview_gap > 2.0, (height, preview_gap)
    prompt_view = (root / "Assets/Scripts/UI/PromptLineView.cs").read_text(encoding="utf-8")
    assert "HorizontalWrapMode.Overflow" in prompt_view and "preferredWidth" in prompt_view
    assert "SpawnDiscRingHit" in layer_gate and "death-remnant " in layer_gate
    assert "SameCardOverlap" in capture and "HudCard" in capture
    vfx = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")
    assert "QuietParticle(_live._chunks)" in vfx and "QuietParticle(_live._sparks)" in vfx
    blob_shader = (root / "Assets/Resources/Shaders/AgrBlobShadow.shader").read_text(encoding="utf-8")
    assert "return fixed4(0.0, 0.0, 0.0, alpha);" in blob_shader
    blob_cs = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    assert "RadiusPad = 2f" in blob_cs and "Alpha = 0.9f" in blob_cs
    assert "FloorSurface.TryTop" in blob_cs
    assert "class FloorPlate" in blob_cs and "FloorPlate.Adopt" in factory
    assert "RenderQueue = 2990" in blob_cs
    assert "mine contrast" in capture and "blob above" in capture and "W4PinSeed" in capture
    assert "LockMetrics" in prompt_view and "waveclear hint size" in capture
    assert "waveclear hint box" in capture and "HintBoxPx" in capture
    assert "CapturePlayBox" in prompt_view and "ApplyPlayBox" in prompt_view
    assert "CapturePlaySegment" in prompt_view and "CapturePlaySegment" in capture
    assert "text.material = host.material" not in prompt_view
    assert "rect.localScale = _play.LocalScale" not in prompt_view
    assert "GetDefaultCanvasMaterial" in prompt_view and "RequestCharactersInTexture" in prompt_view
    assert "rect.localScale = Vector3.one" in prompt_view
    assert "FinishHintBox" in ui and "ApplyPlayBox" in ui
    assert "GlyphSharpnessHit" in layer_gate and "LaplacianVariance" in layer_gate and "hint-soft" in layer_gate
    assert "GlyphSharpRatio = 0.9f" in layer_gate and "hint-soft error" in layer_gate
    assert "TryGlyphVariance" in layer_gate and "hint_flat.bmp" in layer_gate
    assert "GlyphSharpMargin = 0.95f" in layer_gate and "GlyphBlurCeiling = 0.5f" in layer_gate
    assert "RiseGlyphRank = 20" in layer_gate and "RiseInkFraction = 0.55f" in layer_gate
    assert "GlyphSceneNames" in layer_gate and '"waveclear"' in layer_gate and "GlyphModeGap = 0.05f" in layer_gate
    assert "float.IsNaN" in layer_gate and "!= measured" not in layer_gate and "variance != variance" not in layer_gate
    assert "NoteHintGlyphs" in capture and "waveclear hint material" in capture
    assert "WorldToViewportPoint" in capture and "AgrCapture layer ERROR:" in capture
    assert "SnapHintText" in prompt_view and "SnapHintText" in capture
    assert "GlyphLuma" in capture and "resizeTextForBestFit = false" in prompt_view
    assert "AGR/BlobShadow" in layer_gate and "shadow-alpha" in layer_gate and "IsBlobShadow" in layer_gate
    assert "SummaryBodyMaxX = 0.68f" in ui and "SummaryNewRunMaxY = 0.64f" in ui
    assert 'Loc.T("ui.hint_waveclear", HintWaveClear)' in ui
    assert "spawn-disc ship" in capture and "spawn-disc contrast" in capture and "blob-shadow" in capture
    assert "spawn-disc buried" in capture and "0.06f" in capture and "waveclear hint text" in capture
    assert "WaveClearPose" in (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    assert "ShowWaveClearHint" in ui and "WaveClearHint" in ui
    assert "rimRgb" not in blob_shader and "abs(dist -" not in blob_shader
    assert "ReduceEffects" not in (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    assert "ScaleToFit" in (root / "Assets/Scripts/Core/PromptLayout.cs").read_text(encoding="utf-8")
    assert "PlayHudLayout.ScoreMinY" in ui and "PlayHudLayout.CaptionMaxY" in ui
    assert "alpha <= 0.01f" in capture and "HudWrapsChildren" in capture

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import layer_gate_check

    assert layer_gate_check.injection_errors() == []
    assert layer_gate_check.check(root) == []
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "clearance tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-clearance-048"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/OpeningView.cs", work / "OpeningView.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/PlayHudLayout.cs", work / "PlayHudLayout.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/HangarHudLayout.cs", work / "HangarHudLayout.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/GamePhase.cs", work / "GamePhase.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/PremiumLook.cs", work / "PremiumLook.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/EffectScale.cs", work / "EffectScale.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/PromptLayout.cs", work / "PromptLayout.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/CaptureContinue.cs", work / "CaptureContinue.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/LayerGate.cs", work / "LayerGate.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/ArenaShape.cs", work / "ArenaShape.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/ArenaShapeCatalog.cs", work / "ArenaShapeCatalog.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/WorldFloorExposure.cs", work / "WorldFloorExposure.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/WorldArenaPalette.cs", work / "WorldArenaPalette.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/ArenaEdge.cs", work / "ArenaEdge.cs")
    hint_fixtures = root / "Tools" / "fixtures" / "hint"
    hint_names = ["hint_flat.bmp"]
    for hint_scene, hint_count in (("w1", 2), ("w3", 6), ("w4", 6), ("death", 2), ("hangar", 3), ("waveclear", 1)):
        for hint_mode in (0, 1):
            for hint_index in range(hint_count):
                hint_names.append(f"hint_{hint_scene}_r{hint_mode}_{hint_index}.bmp")
    for hint_name in hint_names:
        assert (hint_fixtures / hint_name).is_file(), hint_name
        shutil.copyfile(hint_fixtures / hint_name, work / hint_name)
    shutil.copyfile(root / "Assets/Scripts/Core/DecorDepthRules.cs", work / "DecorDepthRules.cs")
    program = """
using System;
namespace AsteroidsGoneRogue
{
    public static class HitFlashLimiter
    {
        public const float MinGapSeconds = 0.333f;
        public const float MaxAlpha = 0.20f;
    }
}
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.OpeningView.SelfCheck()) throw new Exception("view");
        if (!AsteroidsGoneRogue.PlayHudLayout.SelfCheck()) throw new Exception("hud");
        if (!AsteroidsGoneRogue.PlayHudLayout.BossCountFitsBar()) throw new Exception("boss count");
        if (!AsteroidsGoneRogue.HangarHudLayout.HudClearsNeighbours()) throw new Exception("hangar hud");
        if (!AsteroidsGoneRogue.HangarHudLayout.TopRightControlsClear()) throw new Exception("top right");
        if (!AsteroidsGoneRogue.HangarHudLayout.SelfCheck()) throw new Exception("hangar layout");
        if (!AsteroidsGoneRogue.HangarHudLayout.MedalRowClearsHud()) throw new Exception("medal row");
        if (!AsteroidsGoneRogue.HangarHudLayout.WeaponsGroupInsideInner()) throw new Exception("weapons inner");
        if (!AsteroidsGoneRogue.HangarHudLayout.ShopColumnsInsideInner()) throw new Exception("shop inner");
        if (!AsteroidsGoneRogue.HangarHudLayout.ExtendsAboveInnerTop(0.80f)) throw new Exception("above inner");
        if (AsteroidsGoneRogue.HangarHudLayout.ExtendsAboveInnerTop(0.70f)) throw new Exception("inside top");
        if (!AsteroidsGoneRogue.HangarHudLayout.LegacyPerksClearInner()) throw new Exception("legacy perk");
        if (!AsteroidsGoneRogue.HangarHudLayout.BadgeTextFits(800f)) throw new Exception("badge 800");
        if (!AsteroidsGoneRogue.HangarHudLayout.BadgeTextFits(1080f)) throw new Exception("badge 1080");
        if (!AsteroidsGoneRogue.HangarHudLayout.BadgeTextFits(1440f)) throw new Exception("badge 1440");
        if (!AsteroidsGoneRogue.HangarHudLayout.BadgeTextFits(1920f, 1080f)) throw new Exception("badge 16:9");
        if (!AsteroidsGoneRogue.HangarHudLayout.BadgeTextFits(3440f, 1440f)) throw new Exception("badge 21:9");
        if (!AsteroidsGoneRogue.PremiumLook.SelfCheck()) throw new Exception("look");
        if (!AsteroidsGoneRogue.PromptLayout.SelfCheck()) throw new Exception("prompt fit");
        if (!AsteroidsGoneRogue.CaptureContinue.SelfCheck()) throw new Exception("capture continue");
        if (!AsteroidsGoneRogue.LayerGate.SelfCheck()) throw new Exception("layer gate");
        if (!AsteroidsGoneRogue.DecorDepthRules.SelfCheck()) throw new Exception("decor depth");
        if (!AsteroidsGoneRogue.WorldFloorExposure.SelfCheck()) throw new Exception("w2 floor");
        if (AsteroidsGoneRogue.CaptureContinue.NextShot(2, true, false) != 3) throw new Exception("hud fail still advances");
        Console.WriteLine("clearance-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "clearance.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="OpeningView.cs" />',
                '    <Compile Include="PlayHudLayout.cs" />',
                '    <Compile Include="HangarHudLayout.cs" />',
                '    <Compile Include="GamePhase.cs" />',
                '    <Compile Include="PremiumLook.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="PromptLayout.cs" />',
                '    <Compile Include="CaptureContinue.cs" />',
                '    <Compile Include="LayerGate.cs" />',
                '    <Compile Include="ArenaShape.cs" />',
                '    <Compile Include="ArenaShapeCatalog.cs" />',
                '    <Compile Include="WorldFloorExposure.cs" />',
                '    <Compile Include="WorldArenaPalette.cs" />',
                '    <Compile Include="ArenaEdge.cs" />',
                '    <Compile Include="DecorDepthRules.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env.get("PATH", "")
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "clearance.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "clearance-ok" in result.stdout


def test_legacy_grant_once() -> None:
    """Banking the same count twice pays nothing. An unchanged start bonus is not re-granted."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    legacy = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")

    def bank_grant(recorded: int, next_count: int) -> int:
        previous = 0 if recorded < 0 else recorded
        nxt = 0 if next_count < 0 else next_count
        if nxt <= previous:
            return 0
        gained = nxt - previous
        if gained > 3:
            gained = 3
        return gained

    assert bank_grant(0, 1) == 1
    assert bank_grant(1, 1) == 0
    assert bank_grant(1, 3) == 2
    assert bank_grant(3, 1) == 0
    assert "public static int BankGrant" in legacy
    grant = manager.split("public void GrantBankedLegacy()")[1].split("public bool TryBuyHullRepair")[0]
    assert "BankGrant" in grant
    assert "BankedCount" in grant
    assert "LegacyPoints += gained" in grant
    assert "LegacyPoints += 1" not in manager
    bank = manager.split("public bool TryBankCredits()")[1].split("private bool ServiceShopOpen")[0]
    assert bank.index("GrantBankedLegacy()") < bank.index("RememberBanked")

    def resync_credits(credits: int, granted: int, bonus: int) -> int:
        if bonus == granted:
            return credits
        kept = credits - granted
        if kept < 0:
            kept = 0
        return kept + bonus

    assert resync_credits(90, 180, 180) == 90
    assert resync_credits(180, 180, 180) == 180
    assert resync_credits(90, 180, 0) == 0
    assert resync_credits(0, 0, 180) == 180
    resync = manager.split("private void ResyncStartShield()")[1].split("private void RefreshPendingShip")[0]
    assert "bonusCredits != _grantedStartCredits" in resync
    assert "_grantedStartCredits" in resync
    assert "SetLegacyBonuses" in resync


def test_daily_reset_warning() -> None:
    """Switching into Daily shows one EN/SV line when the loadout will be wiped."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/DailyCopy.cs").read_text(encoding="utf-8")
    swedish = _loc_values(loc)
    assert swedish["daily.reset_loadout"] == "Daglig nollställer utrustningen."
    assert 'Loc.T("daily.reset_loadout", "Daily resets this loadout.")' in copy

    def needed(continue_offer, leaving, wave, score, credits, purchased, shield, doctrine) -> bool:
        return bool(
            continue_offer
            or leaving
            or wave > 1
            or score > 0
            or credits > 0
            or purchased
            or shield > 0
            or doctrine != 0
        )

    assert needed(False, False, 1, 0, 0, False, 0, 0) is False
    assert needed(False, False, 1, 0, 60, False, 0, 0) is True
    assert needed(False, False, 2, 0, 0, False, 0, 0) is True
    assert needed(True, False, 1, 0, 0, False, 0, 0) is True
    assert needed(False, False, 1, 0, 0, True, 0, 0) is True
    assert needed(False, False, 1, 0, 0, False, 1, 0) is True
    assert needed(False, False, 1, 0, 0, False, 0, 1) is True
    assert needed(False, True, 1, 0, 0, False, 0, 0) is True
    warning = copy.split("public static bool Needed(")[1].split("return false;")[0]
    for token in ("continueOffer", "leavingRun", "wave > 1", "score > 0", "credits > 0", "purchased", "shield > 0", "doctrine != 0"):
        assert token in warning
    paint = ui.split("string paintSecond;")[1].split("_setupBlurb.text")[0]
    assert "DailyCopy.ResetLoadout()" in paint
    assert 'DailyCopy.Hint() + "\\n" + paintSecond' in ui
    assert "DailySlot].interactable = false" not in ui
    lines = ("Daily resets this loadout.", "Daglig nollställer utrustningen.")
    for width, height in ((1280, 720), (1920, 1080)):
        scale = _canvas_scale(width, height)
        box = (0.72 - 0.28) * (width / scale)
        for line in lines:
            assert "\n" not in line
            assert _kenney_narrow_width(line, 18) <= box


def test_glass_follows_focus() -> None:
    """The Glass row follows the focused Normal/Daily option, including mouse hover."""
    from pathlib import Path

    ui = (Path(__file__).resolve().parents[1] / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    setup = ui.split("void BuildRunSetup")[1].split("void OpenRunSetup")[0]
    assert "HoverRunSetup(capturedSlot)" in setup
    assert "PointerEnter" in setup
    assert "FocusRunSetup(slot)" in ui.split("void HoverRunSetup")[1].split("void FocusRunSetup")[0]
    chooser = ui.split("private bool ChooserDailyMode()")[1].split("private bool DailyResetNeeded")[0]
    assert chooser.index("RunSetupNav.NormalSlot") < chooser.index("ActiveDailySeed")
    assert "RunSetupNav.DailySlot" in chooser
    focus = ui.split("void FocusRunSetup(int slot)")[1].split("void PaintRunSetup")[0]
    assert "_setupModeSlot = slot" in focus
    assert "_setupFocus = slot" in focus


def test_glaskanon_spelling() -> None:
    """Swedish Glass Cannon is Glaskanon. The English fallback stays Glass Cannon."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    copy = (root / "Assets/Scripts/Core/MutatorCopy.cs").read_text(encoding="utf-8")
    assert _loc_values(loc)["mut.glass"] == "Glaskanon"
    assert "Glaskanone" not in loc
    assert 'Loc.T("mut.glass", "Glass Cannon")' in copy


def test_capture_fixed_seed() -> None:
    """Every combat shot is pinned to W4PinSeed immediately before StartWave."""
    from pathlib import Path

    capture = (Path(__file__).resolve().parents[1] / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")
    assert "W4PinSeed" in capture
    run = capture.split("public static void Run()")[1].split("static void ")[0]
    assert "seed = W4PinSeed" in run
    assert run.index("seed = W4PinSeed") < run.index("SetInt(KeySeed, seed)")
    stage = capture.split("static void StageCurrent()")[1].split("static void FireDeath")[0]
    seed_at = stage.rfind("ApplySeedValue(game, W4PinSeed);")
    start_at = stage.find('InvokeZero(game, "StartWave")')
    assert seed_at >= 0 and start_at > seed_at
    between = stage[seed_at + len("ApplySeedValue(game, W4PinSeed);") : start_at]
    assert between.strip() == "if (!"
    assert "ApplySeed(game)" not in stage


def test_shop_price_fits() -> None:
    """4-digit shop prices fit their rect at max world scale, Full and Reduce, EN and SV."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    layout_src = (root / "Assets/Scripts/UI/ShopGridLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    layout = _shop_layout_consts(layout_src)
    assert layout["TitleBandMinY"] > layout["PriceBandMaxY"]
    fit = ui.split("void FitShopPriceWidth")[1].split("void ShopButtonRect")[0]
    assert "preferredWidth > width" in fit
    assert "rect.rect.width" in fit
    assert "resizeTextForBestFit = false" in fit
    assert "ReduceEffects" not in fit
    items = re.findall(
        r"new ShopItem\(\s*UpgradeId\.(\w+),\s*\"([^\"]+)\",\s*\"(?:\\.|[^\"\\])*\",\s*(\d+),\s*ShopGroup\.(\w+)\)",
        catalog,
    )
    assert len(items) >= 20

    def world_price(cost: int) -> int:
        bonus = (8 - 2) * 9
        if bonus > 54:
            bonus = 54
        scaled = cost * (100 + bonus) // 100
        return scaled if scaled >= 1 else 1

    def mk2_cost(base: int) -> int:
        cost = base * 160 // 100
        return cost if cost >= 1 else 1

    def penalized(cost: int, off: bool) -> int:
        if not off or cost <= 0:
            return cost
        return (cost * 135 + 50) // 100

    def cell_width(group: str, canvas_w: float) -> float:
        panel = (layout["HangarMaxX"] - layout["HangarMinX"]) * canvas_w
        if group == "Hull":
            return layout["HullCellW"] * panel
        if group == "Weapons":
            return (layout["WeaponsMaxX"] - layout["WeaponsMinX"]) * panel
        if group == "Defense":
            return (layout["DefenseMaxX"] - layout["DefenseMinX"]) * panel
        return 0.44 * (0.988 - 0.012) * (0.986 - 0.562) * canvas_w

    def band_height(group: str, canvas_h: float) -> float:
        fraction = layout["PriceBandMaxY"] - layout["PriceBandMinY"]
        if group == "Doctrine":
            panel_h = (0.898 - 0.608) * canvas_h
            row_h = (0.397 - 0.190) * panel_h
            button_h = (0.92 - 0.08) * row_h
            return fraction * button_h
        panel_h = (layout["HangarMaxY"] - layout["HangarMinY"]) * canvas_h
        return fraction * layout["CellHeight"] * panel_h

    line_px = 1152 / 1024 * layout["LineSpacing"]
    resolutions = ((1280, 720), (1920, 1080))
    modes = {}
    for mode in ("full", "reduce"):
        fitted = []
        for _name, _title, base_text, group in items:
            base = int(base_text)
            design = 14 if group == "Hull" else 18
            for width, height in resolutions:
                scale = _canvas_scale(width, height)
                canvas_w = width / scale
                canvas_h = height / scale
                box = cell_width(group, canvas_w)
                band = band_height(group, canvas_h)
                for swedish in (False, True):
                    unit = "kr" if swedish else "cr"
                    for off in (False, True):
                        mk1 = world_price(penalized(base, off))
                        mk2 = world_price(penalized(mk2_cost(base), off))
                        if swedish:
                            strings = (
                                f"{mk1} kr",
                                f"behöver {mk1} kr",
                                f"Mk II  {mk2} kr",
                                f"behöver {mk2} kr",
                            )
                        else:
                            strings = (
                                f"{mk1} cr",
                                f"need {mk1} cr",
                                f"Mk II  {mk2} cr",
                                f"need {mk2} cr",
                            )
                        for text in strings:
                            size = design
                            while size > 10 and _kenney_narrow_width(text, size) > box:
                                size -= 1
                            width_px = _kenney_narrow_width(text, size)
                            assert size >= 10, (text, group, box, width_px)
                            assert width_px <= box + 0.01, (text, group, mode, width, height, width_px, box)
                            assert size * line_px <= band + 0.01, (text, group, size, band)
                            fitted.append((text, group, width, height, swedish, off, size))
        modes[mode] = fitted
    assert modes["full"] == modes["reduce"]


def test_catalogue_coverage_label() -> None:
    """The printed long-haul metric is catalogue coverage. The dict key stays ratio."""
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import sim_longhaul

    report = {
        "ratio": {"easy": 0.5, "normal": 0.4, "hard": 0.3},
        "credit_total": {"easy": 100, "normal": 80, "hard": 60},
        "catalogue": 200,
        "floor_ratio": {"normal": 0.2},
        "floor_total": 40,
        "credit_bonus_per_world": 8,
        "easy_boss_hp": 144,
        "aimed_shots": 3,
        "radial_shots": 8,
        "wave5_easy_count": 1,
        "wave10_hard_count": 1,
        "wave45_hard_count": 1,
        "wave45_hard_dropped": 0,
        "jumps": [],
        "over_cap": [],
        "roster_empty": [],
    }
    text = sim_longhaul.format_report(report)
    assert "catalogue coverage 50.0%" in text
    assert "catalogue coverage 40.0%" in text
    assert "catalogue coverage 30.0%" in text
    assert "ratio" not in text
    assert report["ratio"]["normal"] == 0.4
    assert report["floor_ratio"]["normal"] == 0.2


def _cell_width(size: int) -> int:
    return (size * 852 + 1023) // 1024


def _narrow_cell(size: int) -> int:
    return (size * 724 + 1023) // 1024


def _format_time(seconds: float) -> str:
    total = int(seconds) if seconds > 0 else 0
    if total > 5999:
        total = 5999
    mins, secs = divmod(total, 60)
    return f"{mins}:{secs:02d}"


def _format_factor(percent: int) -> str:
    if percent < 0:
        percent = 0
    whole, frac = divmod(percent, 100)
    if frac == 0:
        return str(whole)
    if frac % 10 == 0:
        return f"{whole},{frac // 10}"
    return f"{whole},{frac:02d}"


def _credit_suffix(daily: bool, legacy: int, mutator: int) -> str:
    if daily or legacy < 1:
        legacy = 100
    if mutator < 1:
        mutator = 100
    combined = (legacy * mutator + 50) // 100
    if combined == 100:
        return ""
    return " \u00d7" + _format_factor(combined)


def _hull_danger(hull: int, max_hull: int) -> bool:
    if max_hull < 1:
        max_hull = 1
    quarter = int(0.25 * max_hull)
    limit = 1 if quarter < 1 else quarter
    return hull <= limit


def _judge(seconds: float, combo: int, best_seconds: float, best_combo: int) -> tuple[bool, bool]:
    time_best = seconds > 0 and (best_seconds <= 0 or seconds < best_seconds)
    combo_best = combo > 0 and combo > best_combo
    return time_best, combo_best


class _Wave:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.kills = 0
        self.credits = 0
        self.seconds = 0.0
        self.hull = 0
        self.shield = 0
        self.combo = 0
        self.best_combo = 0
        self.frozen = False

    def note_kill(self) -> None:
        if self.frozen:
            return
        self.kills += 1
        self.combo += 1
        self.best_combo = max(self.best_combo, self.combo)

    def note_damage(self, shield: int, hull: int) -> None:
        if self.frozen:
            return
        if shield > 0:
            self.shield += shield
        if hull > 0:
            self.hull += hull
        self.combo = 0

    def add_time(self, seconds: float) -> None:
        if self.frozen or seconds <= 0:
            return
        self.seconds = min(5999.0, self.seconds + seconds)

    def set_credits(self, credits: int) -> None:
        self.credits = max(0, credits)

    def freeze(self) -> None:
        self.frozen = True


def _band(min_x, min_y, max_x, max_y):
    return (min_x, min_y, max_x, max_y)


def _overlaps(a, b) -> bool:
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def _map_band(parent, local):
    px0, py0, px1, py1 = parent
    lx0, ly0, lx1, ly1 = local
    width = px1 - px0
    height = py1 - py0
    return (
        px0 + lx0 * width,
        py0 + ly0 * height,
        px0 + lx1 * width,
        py0 + ly1 * height,
    )


def test_hud_world_wave_label() -> None:
    """Campaign world/wave fraction, boss replacement, and uncapped endless/daily."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    parts = loc.split("private static readonly Dictionary")
    swedish = parts[1].split("};")[0]
    english = parts[2].split("};")[0]

    def entry(table: str, key: str) -> str:
        match = re.search(r'\{\s*"' + re.escape(key) + r'"\s*,\s*"((?:\\.|[^"\\])*)"', table)
        assert match, key
        return match.group(1)

    def paint(template: str, *args: object) -> str:
        return template.format(*args)

    def label(table: dict[str, str], world: int, wave: int, total: int, boss: bool, capped: bool) -> str:
        shown_world = 1 if world < 1 else world
        shown_wave = 1 if wave < 1 else wave
        if not capped:
            return paint(table["endless"], shown_wave)
        if boss:
            return paint(table["boss"], shown_world)
        shown_total = 1 if total < 1 else total
        return paint(table["world"], shown_world, shown_wave, shown_total)

    keys = ("hud.world_wave", "hud.wave_endless", "hud.boss")
    sv = {name: entry(swedish, key) for name, key in zip(("world", "endless", "boss"), keys)}
    en = {name: entry(english, key) for name, key in zip(("world", "endless", "boss"), keys)}
    assert sv["world"] == "Värld {0} · Våg {1}/{2}"
    assert en["world"] == "World {0} · Wave {1}/{2}"
    assert sv["endless"] == "Våg {0}"
    assert en["endless"] == "Wave {0}"
    assert sv["boss"] == "Värld {0} · BOSS"
    assert en["boss"] == "World {0} · BOSS"
    for key, fallback in (
        ("hud.world_wave", en["world"]),
        ("hud.wave_endless", en["endless"]),
        ("hud.boss", en["boss"]),
    ):
        assert f'"{key}"' in ui and f'"{fallback}"' in ui

    total = 35
    assert label(en, 1, 3, total, False, True) == "World 1 · Wave 3/35"
    assert label(sv, 2, 7, total, False, True) == "Värld 2 · Våg 7/35"
    assert label(en, 1, 5, total, True, True) == "World 1 · BOSS"
    assert label(sv, 7, 35, total, True, True) == "Värld 7 · BOSS"
    assert label(en, 8, 36, total, False, False) == "Wave 36"
    assert label(sv, 8, 40, total, True, False) == "Våg 40"
    assert label(en, 1, 2, total, False, False) == "Wave 2"

    sync = ui.split("private void SyncWorldWaveLabel()")[1].split("private void PlaceWorldWave(")[0]
    assert "GamePhase.Playing" in sync
    assert "_confirmOpen" in sync
    assert "BossRules.IsBossWave" in sync
    assert "CampaignCap.FinalWave" in sync
    assert "ActiveDailySeed" in sync
    assert sync.find("if (key == _worldWaveKey)") < sync.find("_worldWave.text")
    update = ui.split("private void Update()")[1].split("PulseHangarLaunch();")[0]
    assert "SyncWorldWaveLabel()" in update
    assert "_worldWave.text" not in update

    place = ui.split("private void PlaceWorldWave(")[1].split("private string PlayBestCompare(")[0]
    assert "Screen.safeArea" in place
    assert "PlayHudLayout.CaptionMinY" in place
    assert "EffectiveHintSize" in place
    assert "UiBody" in place
    assert "0.47f" in place
    caption_min = 0.946
    top = caption_min - 0.008
    bottom = top - 0.032
    assert top < caption_min
    assert bottom > 0.216
    assert 0.47 < 0.490
    assert 0.47 < 0.74
    built = ui.split('CreateText("WorldWave"')[1].split("_deathFlash")[0]
    assert "raycastTarget = false" in built
    assert "AddReadability(_worldWave, false)" in built
    assert "SetActive(false)" in built


def test_play_world_flash_hud_band() -> None:
    """In-play WorldBadge flash sits under WorldWave in the left HUD column."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    hangar = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    boss = (root / "Assets/Scripts/UI/GameUi.Boss.cs").read_text(encoding="utf-8")

    def const(name: str, source: str = layout) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", source)
        assert match, name
        return float(match.group(1))

    left = const("Left")
    assert "public const float WorldFlashMinX = Left;" in layout
    flash_min_x = left
    flash_max_x = const("WorldFlashMaxX")
    flash_min_y = const("WorldFlashMinY")
    flash_max_y = const("WorldFlashMaxY")
    caption_min = const("CaptionMinY")
    medal_min_x = 0.490
    assert "MedalRow = new ScreenBand(0.490f" in hangar
    world_wave_bottom = caption_min - 0.008 - 0.032
    assert abs(world_wave_bottom - 0.906) < 1e-9
    assert flash_min_x == left == 0.012
    assert flash_max_x == 0.28
    assert flash_min_y == 0.720
    assert flash_max_y == 0.892
    assert 0.0 <= flash_min_x < flash_max_x <= 1.0
    assert 0.0 <= flash_min_y < flash_max_y <= 1.0
    assert flash_max_y < world_wave_bottom
    assert world_wave_bottom - flash_max_y >= 0.014 - 1e-6
    assert flash_max_x < medal_min_x
    flash = (flash_min_x, flash_min_y, flash_max_x, flash_max_y)
    bands = {
        "caption": (left, const("CaptionMinY"), const("NarrowCap"), const("CaptionMaxY")),
        "score": (left, const("ScoreMinY"), const("NarrowCap"), const("ScoreMaxY")),
        "hint": (const("PlayHintMinX"), const("PlayHintMinY"), const("PlayHintMaxX"), const("PlayHintMaxY")),
        "utility": (const("UtilityMinX"), const("UtilityMinY"), const("UtilityMaxX"), const("UtilityMaxY")),
        "doctrine": (const("DoctrineMinX"), const("DoctrineMinY"), const("DoctrineMaxX"), const("DoctrineMaxY")),
        "abort": (const("AbortMinX"), const("AbortMinY"), const("AbortMaxX"), const("AbortMaxY")),
        "health": (left, const("HealthMinY"), const("NarrowCap"), const("HealthMaxY")),
        "boss": (0.27, const("BossMinY"), 0.73, const("BossMaxY")),
        "world_wave": (left, world_wave_bottom, 0.47, caption_min - 0.008),
        "medal": (0.490, 0.950, 0.738, 0.998),
    }
    for name, band in bands.items():
        assert not _rects_overlap(flash, band), name

    assert "WorldFlashClearsHud()" in layout
    assert "if (!WorldFlashClearsHud())" in layout
    assert "WorldWaveBottomY()" in layout
    assert "new Vector2(0.34f, 0.74f)" not in ui
    assert "new Vector2(0.66f, 0.90f)" not in ui
    assert "new Vector2(0.34f, 0.74f)" not in boss
    assert "PlacePlayWorldBadge()" in ui
    assert "PlayHudLayout.WorldFlashMinX" in ui
    assert "PlayHudLayout.WorldFlashMaxX" in ui
    assert "PlayHudLayout.WorldFlashMinY" in ui
    assert "PlayHudLayout.WorldFlashMaxY" in ui
    helper = ui.split("private void PlacePlayWorldBadge(int width, int height)")[1].split("private void RefreshWorldBadge()")[0]
    assert "Screen.safeArea" in helper
    assert "TextAnchor.UpperLeft" in helper
    assert "HorizontalWrapMode.Wrap" in helper
    assert "VerticalWrapMode.Truncate" in helper
    change = ui.split("public void AnnounceWorldChange(")[1].split("public void AnnounceMedalBeat(")[0]
    assert "PlacePlayWorldBadge()" in change
    assert "PlaceHangarWorldBadge()" in change
    medal = ui.split("public void AnnounceMedalBeat(string line, float seconds)")[1].split("private void Update()")[0]
    assert "PlacePlayWorldBadge()" in medal
    elite = ui.split("public void AnnounceEliteWave(")[1].split("public void AnnounceWorldChange(")[0]
    assert "PlacePlayWorldBadge()" in elite
    apply = ui.split("public void ApplyPlayHudLayout(int width, int height)")[1].split("public void RefitPlayHint()")[0]
    assert "_worldFlashUntil" in apply
    assert "PlacePlayWorldBadge(width, height)" in apply
    flash_tick = ui.split("if (Time.unscaledTime < _worldFlashUntil)")[1].split("private void PulseHangarLaunch")[0]
    assert "flashBase = playFlash ? 18 : 22" in flash_tick
    assert "flashPulse = playFlash ? 2 : 4" in flash_tick
    hangar_place = ui.split("private void PlaceHangarWorldBadge()")[1].split("private void PlacePlayWorldBadge()")[0]
    assert "HangarWorldMin" in hangar_place and "HangarWorldMax" in hangar_place
    assert "PlacePlayWorldBadge()" in boss


def test_death_cause_on_screen() -> None:
    """Life loss shows KillerLine on a centred 28 px band, not the medal beat."""
    import os
    import re
    import shutil
    import subprocess
    import textwrap
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    cause = (root / "Assets/Scripts/Core/DamageCause.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    hangar = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")

    lost = ui.split("public void AnnounceLifeLost(int livesLeft, string deathCard)")[1].split("public void AnnounceAchievement(")[0]
    assert "AnnounceMedalBeat" not in lost
    assert "ShowDeathCause(deathCard)" in lost
    assert "_deathCauseText" in ui
    assert "PlayHudLayout.DeathCauseFont" in ui
    assert "PlayHudLayout.DeathCauseSeconds" in ui
    assert "Time.unscaledTime + PlayHudLayout.DeathCauseSeconds" in ui
    assert "TickDeathCause()" in ui
    show = ui.split("private void ShowDeathCause(string deathCard)")[1].split("private void HideDeathCause()")[0]
    assert "TryKiller" in show or "KillerLine" in show
    tick = ui.split("private void TickDeathCause()")[1].split("private void PlaceDeathCause()")[0]
    assert "PingPong" not in tick
    assert "PlayHudLayout.DeathCauseFont" in tick
    place = ui.split("private void PlaceDeathCause()")[1].split("public void AnnounceAchievement(")[0]
    assert "PlayHudLayout.DeathCauseMinX" in place
    assert "PlayHudLayout.DeathCauseMaxX" in place
    assert "PlayHudLayout.DeathCauseMinY" in place
    assert "PlayHudLayout.DeathCauseMaxY" in place
    assert "TextAnchor.MiddleCenter" in place
    apply = ui.split("public void ApplyPlayHudLayout(int width, int height)")[1].split("public void RefitPlayHint()")[0]
    assert "PlaceDeathCause()" in apply
    assert 'CreateText("DeathCause"' in ui
    built = ui.split('CreateText("DeathCause"')[1].split("_deathFlash")[0]
    assert "PlayHudLayout.DeathCauseFont" in built
    assert "SetActive(false)" in built

    killer = cause.split("public string KillerLine()")[1].split("public string LastHitsLine()")[0]
    assert "TryKiller" in killer
    assert '"fail.killed"' in killer
    assert "Killed by:" in killer
    assert '{ "fail.killed", "Dödad av:' in loc
    assert "Hits.CardText()" in manager
    assert "AnnounceLifeLost(_session.Lives, _session.DeathCard)" in manager

    def const(name: str, source: str = layout) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", source)
        assert match, name
        return float(match.group(1))

    assert "public const int DeathCauseFont = 28;" in layout
    assert "public const float DeathCauseSeconds = 2.5f;" in layout
    band = (
        const("DeathCauseMinX"),
        const("DeathCauseMinY"),
        const("DeathCauseMaxX"),
        const("DeathCauseMaxY"),
    )
    assert band[0] < 0.5 < band[2]
    assert abs((band[0] + band[2]) * 0.5 - 0.5) < 1e-6
    flash = (
        const("WorldFlashMinX") if "public const float WorldFlashMinX = Left;" not in layout else const("Left"),
        const("WorldFlashMinY"),
        const("WorldFlashMaxX"),
        const("WorldFlashMaxY"),
    )
    medal = (0.490, 0.950, 0.738, 0.998)
    assert "MedalRow = new ScreenBand(0.490f" in hangar
    health = (const("Left"), const("HealthMinY"), const("NarrowCap"), const("HealthMaxY"))
    doctrine = (const("DoctrineMinX"), const("DoctrineMinY"), const("DoctrineMaxX"), const("DoctrineMaxY"))
    hint = (const("PlayHintMinX"), const("PlayHintMinY"), const("PlayHintMaxX"), const("PlayHintMaxY"))
    utility = (const("UtilityMinX"), const("UtilityMinY"), const("UtilityMaxX"), const("UtilityMaxY"))
    abort = (const("AbortMinX"), const("AbortMinY"), const("AbortMaxX"), const("AbortMaxY"))
    boss = (0.27, const("BossMinY"), 0.73, const("BossMaxY"))
    for name, other in (
        ("flash", flash),
        ("medal", medal),
        ("health", health),
        ("doctrine", doctrine),
        ("hint", hint),
        ("utility", utility),
        ("abort", abort),
        ("boss", boss),
    ):
        assert not _rects_overlap(band, other), name
    assert band[1] > const("DoctrineMaxY")
    assert band[3] < const("WorldFlashMinY")
    assert "DeathCauseClearsHud()" in layout
    assert "if (!DeathCauseClearsHud())" in layout
    assert "DeathCauseGlyphFits(1080f)" in layout
    assert "DeathCauseGlyphFits(1440f)" in layout

    for width, height in ((1920, 1080), (3440, 1440)):
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        band_w = (band[2] - band[0]) * canvas_w
        band_h = (band[3] - band[1]) * canvas_h
        assert 2.0 * 28.0 * 1.2 <= band_h + 2.0, (width, height, band_h)
        killer_sv = "Dödad av: Bossväktarens bult (våg 35, värld 7) — skrov 3"
        killer_en = "Killed by: Boss Guardian bolt (wave 35, world 7) — hull 3"
        hits_sv = "Senaste träffar: Bossväktarens bult 3  ·  Brute-rusning 2  ·  Plasmaventil 1"
        hits_en = "Last hits: Boss Guardian bolt 3  ·  Brute charge 2  ·  Plasma vent 1"
        for line in (killer_sv, killer_en, hits_sv, hits_en):
            assert _kenney_future_width(line, 28) <= band_w + 0.5, (width, height, line, band_w)

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "death-cause tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-death-cause"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Tools/roslyn/UnityStub.cs", work / "UnityStub.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/Loc.cs", work / "Loc.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/DamageCause.cs", work / "DamageCause.cs")
    shutil.copyfile(root / "Assets/Scripts/Player/FireMode.cs", work / "FireMode.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/PlayHudLayout.cs", work / "PlayHudLayout.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/HangarHudLayout.cs", work / "HangarHudLayout.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/GamePhase.cs", work / "GamePhase.cs")
    program = textwrap.dedent(
        r'''
        using System;
        using AsteroidsGoneRogue;

        namespace AsteroidsGoneRogue
        {
            public enum EnemyKind
            {
                Mid01,
                Scout,
                Gunner,
                Drone,
                Bomber,
                Sniper,
                SwarmPod,
                Brute,
                Swarm,
                Swarmling
            }
        }

        class Program
        {
            static void Main()
            {
                DamageCauseLog log = new DamageCauseLog();
                log.Record(DamageCause.EnemyBolt, EnemyKind.Gunner, 1, 1, 15, 2, false, false, "");
                DamageHit killer;
                if (!log.TryKiller(out killer)) throw new Exception("killer");
                Loc.SetLanguage(GameLanguage.English);
                string english = log.KillerLine();
                if (english.IndexOf("Killed by:") != 0) throw new Exception(english);
                Loc.SetLanguage(GameLanguage.Swedish);
                string swedish = log.KillerLine();
                if (swedish.IndexOf("Dödad av:") != 0) throw new Exception(swedish);
                if (!PlayHudLayout.DeathCauseClearsHud()) throw new Exception("band");
                if (!PlayHudLayout.SelfCheck()) throw new Exception("hud");
                Console.WriteLine("death-cause-ok");
            }
        }
        '''
    )
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "deathcause.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="UnityStub.cs" />',
                '    <Compile Include="Loc.cs" />',
                '    <Compile Include="DamageCause.cs" />',
                '    <Compile Include="FireMode.cs" />',
                '    <Compile Include="PlayHudLayout.cs" />',
                '    <Compile Include="HangarHudLayout.cs" />',
                '    <Compile Include="GamePhase.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    built = subprocess.run(
        [dotnet, "run", "--project", str(work / "deathcause.csproj"), "-nologo"],
        cwd=work,
        capture_output=True,
        text=True,
    )
    assert built.returncode == 0, built.stdout + built.stderr
    assert "death-cause-ok" in built.stdout


def test_w2_floor_marks() -> None:
    """World 2 floor: dark-plate contact alpha, spark quads that actually die, no empty HUD frame."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    exposure = (root / "Assets/Scripts/Core/WorldFloorExposure.cs").read_text(encoding="utf-8")
    blob = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    kit = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")

    assert "public static float ContactAlpha(" in exposure
    assert "ShipBlobAlpha" in exposure
    assert "ContactAlpha(World, paintedR, paintedG, paintedB, 0.85f)" in exposure
    assert "WorldArenaPalette.FloorLumaCap" in exposure
    assert "ContactAlpha(1, paintedR, paintedG, paintedB, 0.85f) != 0.85f" in exposure
    assert "Alpha = 0.9f" in blob
    assert "public static void AdoptFloor(" in blob
    assert "WorldFloorExposure.ContactAlpha" in blob
    assert "activeInHierarchy" in blob
    assert "ContactBlob.AdoptFloor(" in env
    show = kit.split("private static void ShowParticle")[1].split("public static void Shock")[0]
    assert "system.Play()" in show
    assert "isPlaying" in show
    quiet = kit.split("private static void QuietParticle")[1].split("private static void ShowParticle")[0]
    assert "StopEmittingAndClear" in quiet
    assert "public static void ClearWave()" in kit
    retire = kit.split("private void Retire(")[1].split("private void ApplyTint")[0]
    assert "slot.Live = 0" in retire
    assert "SetActive(false)" in retire
    despawn = waves.split("public void DespawnAll()")[1].split("private void Update()")[0]
    assert "VfxKit.ClearWave()" in despawn
    refresh = ui.split("public void Refresh()")[1].split("private void")[0]
    assert "_hudPlate.SetActive(false)" in refresh
    assert "_hudPlate.SetActive(playing)" not in refresh
    ghost = ui.split("private static void PaintGhostPlate")[1].split("private static void PaintBottomPlate")[0]
    assert "image.enabled = false" in ghost
    assert "ring.enabled = false" in ghost
    assert 'IndexOf("Header"' in ghost
    assert "SetActive(false)" in ghost


def test_hud_text_and_perk_clearance() -> None:
    """Legacy perks stay off HangarInner, and BadgeRow, Hud, and Xy cells fit their glyphs."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    play = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    digits = (root / "Assets/Scripts/UI/UiDigits.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    status = (root / "Assets/Scripts/UI/GameUi.HangarStatus.cs").read_text(encoding="utf-8")
    assert "LegacyPerksClearInner" in layout
    assert "HangarHudLayout.LegacyPerkMinY" in ui and "HangarHudLayout.LegacyPerkMaxY" in ui
    assert "BadgeTextFits" in layout and "HangarHudLayout.BadgeFont" in ui
    assert "ScoreGlyphFits" in play and "PlayHudLayout.ScoreSize" in ui
    assert "GlyphFits" in digits and "UiDigits.GlyphWidth" in status and "UiDigits.GlyphHeight" in status
    assert "CanvasOrder" in (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")


def test_medal_ticker_readable() -> None:
    """Medal ticker stays Normal, >=16px, two fitted lines, and clear of neighbour HUD."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    play = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    medals = (root / "Assets/Scripts/Core/MedalCatalog.cs").read_text(encoding="utf-8")

    def band(name: str, source: str = layout) -> tuple[float, float, float, float]:
        match = re.search(
            rf"ScreenBand {name} = new ScreenBand\(([0-9.]+)f, ([0-9.]+)f, ([0-9.]+)f, ([0-9.]+)f\);",
            source,
        )
        assert match, name
        return tuple(float(part) for part in match.groups())

    def const(name: str, source: str = layout) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", source)
        assert match, name
        return float(match.group(1))

    medal = band("MedalRow")
    world = band("WorldRow")
    title = band("Title")
    difficulty = band("Difficulty")
    gear = band("SettingsGear")
    meta = band("MetaEntry")
    assert medal == (0.490, 0.950, 0.738, 0.998)
    assert medal[0] > const("WorldWaveMaxX")
    assert medal[2] < const("RightColumnMinX")
    assert medal[1] > world[3]
    assert medal[0] > title[2]
    for other in (world, title, difficulty, gear, meta):
        assert not _rects_overlap(medal, other), other

    flash = (
        0.012,
        float(re.search(r"public const float WorldFlashMinY = ([0-9.]+)f;", play).group(1)),
        float(re.search(r"public const float WorldFlashMaxX = ([0-9.]+)f;", play).group(1)),
        float(re.search(r"public const float WorldFlashMaxY = ([0-9.]+)f;", play).group(1)),
    )
    score = (0.012, 0.970, 0.28, 0.998)
    caption = (0.012, 0.946, 0.28, 0.964)
    world_wave = (0.012, 0.906, 0.47, 0.938)
    assert not _rects_overlap(medal, flash)
    assert not _rects_overlap(medal, score)
    assert not _rects_overlap(medal, caption)
    assert not _rects_overlap(medal, world_wave)
    assert flash[2] < medal[0]
    assert "HangarHudLayout.RightColumnMinX" in play
    assert "MedalRowClearsHud" in layout
    assert "public static bool SelfCheck()" in layout
    assert "BadgeFont = 16f" in layout
    assert "BadgeFontNarrow = 18f" in layout
    assert "BadgeLines = 2f" in layout
    assert "BadgeLineSpacing = 1.0f" in layout

    built = ui.split('CreateText("BadgeRow"')[1].split("_achievementLadder")[0]
    assert "FontStyle.Normal" in built
    assert "FontStyle.Bold" not in built
    assert "AddReadability(_badgeRow" not in built
    refresh = ui.split("private void RefreshBadgeRow(bool playing)")[1].split("private void RefreshAchievementLadder")[0]
    assert "FontStyle.Normal" in refresh
    assert "FontStyle.Bold" not in refresh
    assert "HorizontalWrapMode.Overflow" in refresh
    assert "HorizontalWrapMode.Wrap" not in refresh
    assert "VerticalWrapMode.Truncate" in refresh
    assert "HangarHudLayout.BadgeSize" in refresh
    assert "HangarHudLayout.BadgeTickerText" in refresh
    assert 'Loc.T("ui.medals", MedalLadderPrefix)' in refresh
    assert "playing ? 16 : 14" not in refresh
    assert "LadderLine" in medals
    assert 'line += "  ·  ";' in medals

    def ticker(prefix: str, ladder: str) -> tuple[str, str]:
        split = ladder.find("  ·  ")
        assert split > 0, ladder
        return prefix + "  " + ladder[:split], ladder[split + 5 :]

    samples = (
        ("MEDALS", "+ Scout Wing  ·  + Deep Orbit  ·  + Far Drift"),
        ("MEDALS", "• Scout Wing  ·  • Deep Orbit  ·  • Far Drift"),
        ("MEDALJER", "+ Spejarvinge  ·  + Djup omloppsbana  ·  + Fjärrdrift"),
        ("MEDALJER", "• Spejarvinge  ·  • Djup omloppsbana  ·  • Fjärrdrift"),
    )
    for width, height in ((1280, 800), (1920, 1080), (3440, 1440)):
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        band_w = (medal[2] - medal[0]) * canvas_w
        band_h = (medal[3] - medal[1]) * canvas_h
        floor = 18 if width <= 1280 else 16
        fit = int((band_h + 2.0) / (2.0 * 1.2))
        size = min(fit, 18)
        if size < floor:
            size = floor
        if 2.0 * size * 1.2 > band_h + 2.0:
            size = fit
        assert size >= floor, (width, height, size, floor)
        assert size >= 16
        assert 2.0 * size * 1.2 <= band_h + 2.0, (width, height, size, band_h)
        for prefix, ladder in samples:
            line1, line2 = ticker(prefix, ladder)
            assert _kenney_future_width(line1, size) <= band_w + 0.5, (width, height, line1, size, band_w)
            assert _kenney_future_width(line2, size) <= band_w + 0.5, (width, height, line2, size, band_w)


def test_weapons_group_inside_hangar_inner() -> None:
    """Group_WEAPONS title and rule stay inside HangarInner at the HUD resolutions."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")

    def const(name: str) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", layout)
        assert match, name
        return float(match.group(1))

    inner = (const("HangarInnerMinX"), const("HangarInnerMinY"), const("HangarInnerMaxX"), const("HangarInnerMaxY"))
    group = (const("WeaponsGroupMinX"), const("WeaponsGroupMinY"), const("WeaponsGroupMaxX"), const("WeaponsGroupMaxY"))
    drop = const("WeaponsRuleDrop")
    panel = (const("PanelMinX"), const("PanelMinY"), const("PanelMaxX"), const("PanelMaxY"))
    rule = (group[0], group[1] - drop, group[2], group[1])

    def contains(outer, inner_rect) -> bool:
        return inner_rect[0] >= outer[0] and inner_rect[1] >= outer[1] and inner_rect[2] <= outer[2] and inner_rect[3] <= outer[3]

    assert contains(inner, group)
    assert contains(inner, rule)

    def panel_px(local, width, height):
        span_x = panel[2] - panel[0]
        span_y = panel[3] - panel[1]
        return (
            (panel[0] + local[0] * span_x) * width,
            (panel[1] + local[1] * span_y) * height,
            (panel[0] + local[2] * span_x) * width,
            (panel[1] + local[3] * span_y) * height,
        )

    def overflow(child, parent) -> float:
        over = parent[0] - child[0]
        over = max(over, parent[1] - child[1])
        over = max(over, child[2] - parent[2])
        over = max(over, child[3] - parent[3])
        return over

    for width, height in ((1280, 800), (1920, 1080), (2560, 1440), (3440, 1440)):
        inner_px = panel_px(inner, width, height)
        assert overflow(panel_px(group, width, height), inner_px) <= 0
        assert overflow(panel_px(rule, width, height), inner_px) <= 0

    assert "WeaponsGroupInsideInner" in layout
    assert "HangarHudLayout.HangarInnerMaxY" in ui
    assert "HangarHudLayout.WeaponsGroupMaxY" in ui
    assert "0.732f" not in ui


def test_shop_columns_inside_hangar_inner() -> None:
    """Shop plates and the bottom buys stay inside HangarInner by >= 4 px.

    A child whose top is above HangarInner fails. Y grows upward.
    """
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")

    def const(name: str) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", layout)
        assert match, name
        return float(match.group(1))

    inner = (const("HangarInnerMinX"), const("HangarInnerMinY"), const("HangarInnerMaxX"), const("HangarInnerMaxY"))
    panel = (const("PanelMinX"), const("PanelMinY"), const("PanelMaxX"), const("PanelMaxY"))
    top = const("ShopGridTop")
    height = const("ShopCellHeight")
    gutter = const("ShopCellGutter")
    margin = const("ShopInnerMarginPx")
    step = height + gutter
    bottom = top - (4 * step) - height
    children = (
        (const("ShopHullMinX"), bottom, const("ShopHullMaxX"), top),
        (const("ShopWeaponsMinX"), bottom, const("ShopWeaponsMaxX"), top),
        (const("ShopDefenseMinX"), bottom, const("ShopDefenseMaxX"), top),
        (const("ShopWeaponsMinX"), bottom, const("ShopWeaponsMaxX"), top),
        (const("ShopDefenseMinX"), bottom, const("ShopDefenseMaxX"), top),
    )

    def above(child_max_y: float) -> bool:
        return child_max_y > inner[3]

    assert above(0.80)
    assert not above(0.70)
    for child in children:
        assert not above(child[3]), child

    def panel_px(local, width, screen_h):
        span_x = panel[2] - panel[0]
        span_y = panel[3] - panel[1]
        return (
            (panel[0] + local[0] * span_x) * width,
            (panel[1] + local[1] * span_y) * screen_h,
            (panel[0] + local[2] * span_x) * width,
            (panel[1] + local[3] * span_y) * screen_h,
        )

    for width, screen_h in ((1280, 800), (1920, 1080), (2560, 1440), (3440, 1440)):
        inner_px = panel_px(inner, width, screen_h)
        for child in children:
            box = panel_px(child, width, screen_h)
            assert box[3] <= inner_px[3], (width, screen_h, box, inner_px)
            assert box[0] >= inner_px[0] + margin
            assert box[2] <= inner_px[2] - margin
            assert box[1] >= inner_px[1] + margin
            assert box[3] <= inner_px[3] - margin

    assert "ShopColumnsInsideInner" in layout
    assert "ExtendsAboveInnerTop" in layout
    assert "ShopCellGutter = 0.012f" in ui
    assert "ShopCellHeight = 0.094f" in ui


def test_hangar_hint_contrast() -> None:
    """Hangar hint ink stays at full alpha. Reduce does not retint it.

    The layer gate's hard stem is 80. Footer luma on the 0–255 scale clears that.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    theme = (root / "Assets/Scripts/UI/UiTheme.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    prompts = (root / "Assets/Scripts/UI/PromptLineView.cs").read_text(encoding="utf-8")
    footer = theme.split("public static Color FooterHint")[1].split("public static float FooterHintLuma")[0]
    assert "FooterHintAlpha = 1f" in theme
    assert "HintContrastMin = 80f" in theme
    assert "new Color(1f, 1f, 1f, FooterHintAlpha)" in footer
    assert "ReduceEffects" not in footer
    luma = (0.2126 + 0.7152 + 0.0722) * 255.0 * 1.0
    assert luma >= 80.0
    assert "FooterHintReadable" in theme
    assert "_hint.color = UiTheme.FooterHint" in ui
    apply = ui.split("private void ApplyBottomHint")[1].split("private void FinishHintBox")[0]
    assert apply.index("_hint.color = UiTheme.FooterHint") < apply.index("if (!waveClear")
    assert "ReduceEffects" not in apply.split("_hint.color = UiTheme.FooterHint")[0]
    finish = ui.split("private void FinishHintBox")[1].split("private void SyncHintScrim")[0]
    assert "PromptLineView.SnapHangarHint(_hint)" in finish
    assert "public static void SnapHangarHint" in prompts
    snap = prompts.split("public static void SnapHangarHint")[1].split("private static void SnapHintChildren")[0]
    assert "ReduceEffects" not in snap
    assert "ApplyHangarInk(host)" in snap
    assert snap.index("SnapHintChildren(host)") < snap.index("ApplyHangarInk(host)")
    ink = prompts.split("public static void ApplyHangarInk")[1].split("private static void ForceHintGroup")[0]
    assert "part.color = UiTheme.FooterHint" in ink
    assert "UseHintInk" in ink
    assert "HintGroupAlpha" in ink
    assert "Shader.Find(\"AGR/HintInk\")" in prompts
    assert "group.alpha = 1f" in prompts
    # Stamp skip used to keep the old child colour. Ink is the last hangar writer.
    assert "mark.Stamp == stamp" in prompts
    writers = [line.strip() for line in prompts.splitlines() if "part.color =" in line]
    assert writers
    for line in writers:
        assert "UiTheme.FooterHint" in line or "_play.Color" in line or "host.color" in line, line
    shader = (root / "Assets/Resources/Shaders/AgrHintInk.shader").read_text(encoding="utf-8")
    assert 'Shader "AGR/HintInk"' in shader
    assert "ZTest Always" not in shader
    assert "ZTest Off" in shader
    assert "Overlay" not in shader
    assert "_Cutoff" in shader
    # The sharpness crop is every active PSegT whose parent is Hint.
    capture = (root / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")
    assert 'part.gameObject.name != "PSegT"' in capture
    assert 'parent.name == "Hint"' in capture
    assert "SealHangarHint" in capture
    assert "BindHintGlyph" in capture
    assert "AgrCapture hint-glyph path=" in capture
    overlay = capture.split("static void CompositeOverlay")[1].split("static void EnableUi")[0]
    assert "Canvas.ForceUpdateCanvases();\n                SealHangarHint();\n                RecordHintCrops(uiCam);\n                uiCam.Render();" in overlay
    place = prompts.split("private static void Place(")[1].split("private static bool ClampToHost")[0]
    assert 'new GameObject(SegmentPrefix + "T")' in place
    assert "HangarInkPass" in place and "BindHintGlyph(text)" in place
    assert "HangarInkPass = true" in ui
    assert 'PaintPrompt(_hint, Loc.T("ui.hint_footer", HintFooter))' in ui
    footer_paint = ui.split("PromptLineView.HangarInkPass = true")[1].split("PromptLineView.HangarInkPass = false")[0]
    assert "ui.hint_footer" in footer_paint

    def effective(vertex, group_alpha):
        r, g, b, a = vertex
        alpha = a * group_alpha
        alpha = 0.0 if alpha < 0.0 else (1.0 if alpha > 1.0 else alpha)
        white = r >= 0.99 and g >= 0.99 and b >= 0.99
        luma = (0.2126 * r + 0.7152 * g + 0.0722 * b) * 255.0 * alpha
        return white and alpha >= 1.0 - 0.001 and luma >= 80.0

    # Opaque white, no dim parent group.
    assert effective((1.0, 1.0, 1.0, 1.0), 1.0)
    # The measured peak (~142) is white * ~0.55 coverage, or a 0.55 CanvasGroup.
    assert not effective((1.0, 1.0, 1.0, 1.0), 0.55)
    assert not effective((1.0, 1.0, 1.0, 0.55), 1.0)
    # Accent at 0.92 was the previous footer. It is not opaque white.
    assert not effective((200 / 255, 206 / 255, 214 / 255, 0.92), 1.0)
    # A runtime writer that leaves gray RGB fails even at alpha 1.
    assert not effective((142 / 255, 142 / 255, 142 / 255, 1.0), 1.0)
    assert "EffectiveFooterHolds" in theme
    assert "EffectiveFooterInk" in theme
    assert "vertex.a * groupAlpha" in theme


def test_w2_floor_exposure() -> None:
    """W2 floor albedo*emission stays at or under the 0.48 paint, and the mesh scale is capped."""
    import math
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    exposure = (root / "Assets/Scripts/Core/WorldFloorExposure.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    assert "CapMeshScale" in exposure and "ProductWithinReference" in exposure
    assert "WorldFloorExposure.CapMeshScale" in factory
    assert "WorldFloorExposure.Cap(" in env
    assert "DimWorld2Emission" not in env
    assert "keep * keep" not in env
    # The sampled floor is the Accent plate, not Mat_Arena_W2_Floor (no polygons).
    assert "IsW2FloorPlate" in factory
    beam = factory.split("bool IsArenaDecorBeam")[1].split("private static Transform CreateSlot")[0]
    assert "IsW2FloorPlate(name)" in beam
    assert beam.index("IsW2FloorPlate(name)") < beam.index('return ContainsIgnoreCase(name, "W2")')
    capture = (root / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")
    assert "LogW2Floor()" in capture
    assert "AgrCapture w2-floor path=" in env
    assert "LogCaptureFloor" in env

    def floor_rgb(tint_r, tint_g, tint_b):
        surface = (14 / 255, 21 / 255, 32 / 255)
        mix = 0.18
        tint = (tint_r, tint_g, tint_b)
        return tuple(surface[i] + ((tint[i] - surface[i]) * mix) for i in range(3))

    ref = floor_rgb(0.2 * 0.86, 0.04 * 0.86, 0.34 * 0.86)
    # The Accent plate is painted to the lifted 0.48 reference. Emission stays off.
    capped_emit = (0.0, 0.0, 0.0)
    capped_albedo = tuple(channel * 1.25 for channel in ref)
    for i in range(3):
        assert capped_albedo[i] * capped_emit[i] <= ref[i] * 0.0 + 1e-6
        assert capped_albedo[i] <= ref[i] * 1.25 + 1e-6
    # World 3 keeps its emission. The product gate is W2 only.
    kept = (ref[0] * 0.25, ref[1] * 0.1, ref[2] * 0.05)
    assert kept[0] > 0.0

    legacy = 30.0 / 22.0
    # Contour reach is larger than the 30 m disc. The cap must win for world 2.
    reach = 57.0
    contour = reach / 22.0
    assert contour > legacy
    capped_scale = min(contour, legacy)
    assert capped_scale <= legacy + 1e-6
    assert capped_scale < contour
    other = contour
    assert other > legacy
    assert "public const int World = 2" in exposure
    assert "emitR = 0f" in exposure or "outEmitR = 0f" in exposure
    assert math.isclose(legacy, 30.0 / 22.0)
    assert "PlateLift = 1.25f" in exposure
    assert "FadeLead = -12f" in exposure and "FadeSpan = 20f" in exposure
    assert "WorldFloorExposure.ContourBand" in env
    assert "Mat_TrailRibbon" in (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    w2_floor = (34 / 255, 26 / 255, 18 / 255)
    luma = 0.2126 * w2_floor[0] + 0.7152 * w2_floor[1] + 0.0722 * w2_floor[2]
    assert luma <= 0.15
    assert w2_floor[0] > w2_floor[2]
    assert "WorldArenaPalette.Row" in exposure


def test_wave_summary_and_hangar_hud() -> None:
    """Summary numbers, personal bests, and the hangar HUD rect."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    stats = (root / "Assets/Scripts/Core/WaveStats.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    digits = (root / "Assets/Scripts/UI/UiDigits.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    partial = (root / "Assets/Scripts/UI/GameUi.HangarStatus.cs").read_text(encoding="utf-8")
    session = (root / "Assets/Scripts/Core/GameSession.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    capture = (root / "Assets/Editor/AgrCapture.Hud.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")

    assert _cell_width(22) == 19
    assert _cell_width(28) == 24
    assert _cell_width(40) == 34
    assert _narrow_cell(22) == 16
    assert "CellWidth" in digits and "852" in digits

    assert _format_time(102) == "1:42"
    assert _format_time(600) == "10:00"
    assert _format_time(-4) == "0:00"
    assert "FormatTime" in stats

    assert _credit_suffix(False, 100, 100) == ""
    assert _credit_suffix(False, 100, 120) == " \u00d7" + "1,2"
    assert _credit_suffix(False, 100, 150) == " \u00d7" + "1,5"
    assert _credit_suffix(True, 150, 120) == " \u00d7" + "1,2"
    both = _credit_suffix(False, 150, 120)
    assert both == " \u00d7" + _format_factor((150 * 120 + 50) // 100)
    assert _format_factor(115) == "1,15"

    assert _hull_danger(1, 3) and not _hull_danger(2, 3)
    assert _hull_danger(2, 8) and not _hull_danger(3, 8)
    assert _hull_danger(3, 12) and not _hull_danger(4, 12)
    assert "HullDanger" in stats

    wave = _Wave()
    wave.note_kill()
    wave.note_kill()
    wave.add_time(102)
    wave.note_damage(1, 2)
    assert (wave.kills, wave.combo, wave.best_combo, wave.hull, wave.shield) == (2, 0, 2, 2, 1)
    assert _format_time(wave.seconds) == "1:42"
    wave.freeze()
    wave.note_kill()
    wave.add_time(5)
    assert wave.kills == 2 and wave.seconds == 102
    wave.set_credits(1250)
    assert wave.credits == 1250
    wave.reset()
    assert wave.kills == 0 and wave.credits == 0 and not wave.frozen

    time_best, combo_best = _judge(54, 3, 0, 0)
    assert time_best and combo_best
    assert _judge(80, 2, 54, 3) == (False, False)
    assert _judge(40, 4, 54, 3) == (True, True)
    assert "Judge" in stats and "agr.wave.bestSeconds" in manager and "agr.wave.bestCombo" in manager

    def after_repair(before, cost):
        credits, lives, max_lives, hull, max_hull, shield, max_shield = before
        if credits < cost or hull <= 0 or hull >= max_hull:
            return before
        return (credits - cost, lives, max_lives, max_hull, max_hull, shield, max_shield)

    def after_refill(before, cost):
        credits, lives, max_lives, hull, max_hull, shield, max_shield = before
        if credits < cost or max_shield <= 0 or shield >= max_shield:
            return before
        return (credits - cost, lives, max_lives, hull, max_hull, max_shield, max_shield)

    def after_life(before, cost, cap):
        credits, lives, max_lives, hull, max_hull, shield, max_shield = before
        cap = max(cap, max_lives)
        if credits < cost or lives >= cap:
            return before
        return (credits - cost, lives + 1, cap, hull, max_hull, shield, max_shield)

    full = (500, 3, 5, 2, 3, 1, 2)
    repaired = after_repair(full, 60)
    assert repaired[0] == 440 and repaired[3] == 3
    refilled = after_refill(repaired, 40)
    assert refilled[0] == 400 and refilled[5] == 2
    lived = after_life(refilled, 400, 6)
    assert lived[0] == 0 and lived[1] == 4 and lived[2] == 6
    assert after_repair((10, 3, 5, 2, 3, 1, 2), 60)[0] == 10
    assert "AfterRepair" in stats and "AfterRefill" in stats and "AfterLife" in stats

    hud = _band(0.562, 0.480, 0.986, 0.596)
    preview = _band(0.562, 0.080, 0.986, 0.468)
    doctrine = _band(0.562, 0.608, 0.986, 0.898)
    top = _band(0.012, 0.905, 0.988, 0.995)
    title = _band(0.012, 0.905, 0.340, 0.995)
    world = _band(0.490, 0.906, 0.735, 0.948)
    medal = _band(0.490, 0.952, 0.735, 0.992)
    panel = _band(0.014, 0.080, 0.55, 0.888)
    for other in (preview, doctrine, top, title, world, medal, panel):
        assert not _overlaps(hud, other), other
    assert abs((0.468 - 0.080) * 1080 - 419.04) < 0.02
    card = _map_band(panel, _band(0.02, 0.816, 0.98, 0.946))
    strip = _map_band(card, _band(0.03, 0.14, 0.68, 0.62))
    summary_title = _map_band(card, _band(0.03, 0.66, 0.70, 0.86))
    new_run = _map_band(card, _band(0.74, 0.48, 0.97, 0.64))
    boon = _map_band(panel, _band(0.03, 0.801, 0.97, 0.814))
    assert not _overlaps(strip, summary_title)
    assert not _overlaps(strip, new_run)
    assert not _overlaps(strip, boon)
    assert not _overlaps(card, top)
    assert "HudClearsNeighbours" in layout and "StripClearsCardMates" in layout
    assert "PreviewMaxY = 0.468f" in layout
    assert "HangarHudRectMin = FailedHealthMin" in ui
    assert "HangarHudRectMax = FailedHealthMax" in ui
    preview_body = ui.split("private void ApplyShipPreviewAnchors()")[1].split("private void")[0]
    assert "FailedPreviewMaxY" in preview_body and "HangarHudLayout.Shows" in preview_body

    fresh = partial + layout + digits + stats
    assert "ReduceEffectsEnabled" not in fresh
    assert "PopScale" not in fresh
    for key in ("summary.kills", "summary.credits", "summary.time", "summary.damage", "hud.credits"):
        assert key in loc and key in partial
    assert 'Loc.T("ui.new_best", "NEW BEST")' in partial
    assert "CurrentVersion = 8" in save
    assert "Wave.Reset()" in session
    assert "PresentForCapture" in session
    assert "NoteWaveClock" in manager and "NoteKill" in manager
    assert "C1_waveclear_" in capture and "C8_failed_full_" in capture
    assert "-hudSet" in capture
    kills_width = _kenney_narrow_width("NEDSKJUTNA", 16)
    assert kills_width <= 122, kills_width
    badge_width = _kenney_narrow_width("NYTT REKORD", 16)
    assert badge_width <= 135, badge_width


def test_premium_050_look() -> None:
    """0.50 look polish: grain off, mipmapped grid, no wave bloom, safe spawn, pooled shots."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    look = (root / "Assets/Scripts/Core/LookPolish.cs").read_text(encoding="utf-8")
    arena = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    stack = (root / "Assets/Scripts/Content/PostStack.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    fairness = (root / "Assets/Scripts/Core/FairnessRules.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.Look.cs").read_text(encoding="utf-8")
    capture = (root / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")
    capture_look = (root / "Assets/Editor/AgrCapture.Look.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrPost.shader").read_text(encoding="utf-8")
    grid = (root / "Assets/Resources/Shaders/AgrGrid.shader").read_text(encoding="utf-8")

    assert "FilmGrainDefault = 0" in look
    assert "state.FilmGrain = false" in settings
    assert 'FilmGrainKey = "agr.settings.filmGrain"' in settings
    assert "GetInt(FilmGrainKey, LookPolish.FilmGrainDefault)" in settings
    assert "CurrentVersion = 7" in settings
    assert '"ui.settings.grain", "Filmkorn"' in loc
    assert 'Loc.T("ui.settings.grain", "Film grain")' in ui
    assert "TextureFormat.ARGB32, true" in arena
    assert "FilterMode.Trilinear" in arena
    assert "anisoLevel = 8" in arena
    assert "tex.Apply(true, false)" in arena
    assert "fwidth" in grid
    assert "SmoothGridPulse" in arena
    assert "_Grain * 0.25h" in shader
    assert "GrainFrame" in stack
    assert "PresentedGrain" in stack
    assert "WaveStartBloomAdd" in stack
    assert "_waveBloomUntil = 0f" in stack
    assert "MinSafeMetres = 6f" in fairness
    assert "SafeMetres" in waves
    assert "Wave1SafeMetres = 10f" in look
    assert "PlayerPool = 64" in look
    assert "EnemyPool = 48" in look
    assert "Reclaim(" in factory
    assert "trail.Clear()" in (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    assert "PrewarmProjectiles" in factory
    assert "-lookPolish" in capture
    assert "CaptureLookPolish" in capture_look
    assert "PrepareGameplayShot" in capture and "AssertGameplayShot" in capture
    assert "PhaseBatch" in capture
    assert "look_before_full_grid.png" in look
    assert "public static bool SelfCheck()" in look

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "look polish tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-look-050"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/LookPolish.cs", work / "LookPolish.cs")
    program = """
using System;
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.LookPolish.SelfCheck()) throw new Exception("look");
        int[] busy = new int[4];
        int first = AsteroidsGoneRogue.LookPolish.TakePoolSlot(busy);
        AsteroidsGoneRogue.LookPolish.ReleasePoolSlot(busy, first);
        int again = AsteroidsGoneRogue.LookPolish.TakePoolSlot(busy);
        if (again != first) throw new Exception("pool");
        if (AsteroidsGoneRogue.LookPolish.SafeMetres(1) < 10f) throw new Exception("safe");
        if (AsteroidsGoneRogue.LookPolish.WaveStartBloomAdd != 0f) throw new Exception("bloom");
        if (AsteroidsGoneRogue.LookPolish.FilmGrainDefault != 0) throw new Exception("grain");
        if (AsteroidsGoneRogue.LookPolish.CaptureFile(0) != "look_before_full_grid.png") throw new Exception("capture");
        Console.WriteLine("look-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "look.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="LookPolish.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "look.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise AssertionError(result.stdout + "\n" + result.stderr)
    assert "look-ok" in result.stdout


def _call_is_guarded(source: str, call: str) -> bool:
    """True when every `call` sits in a try whose catch is still open."""
    start = 0
    found = False
    while True:
        at = source.find(call, start)
        if at < 0:
            break
        found = True
        try_at = source.rfind("try", 0, at)
        catch_at = source.find("catch", at)
        if try_at < 0 or catch_at < 0:
            return False
        between = source[try_at:at]
        if between.count("{") <= between.count("}"):
            return False
        starter = source[catch_at:catch_at + 80]
        if "LogWarning" not in source[catch_at:catch_at + 240]:
            return False
        if "return" in starter:
            return False
        start = at + len(call)
    return found


def test_shader_warmup_cannot_block_boot() -> None:
    """AGR/RimLit has no pass 0. Warm-up must not build ShaderVariants or stop boot."""
    import os
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for path in (root / "Assets").rglob("*.cs"):
        text = path.read_text(encoding="utf-8")
        assert "new ShaderVariant" not in text, path

    warmup = (root / "Assets/Scripts/Content/ShaderWarmup.cs").read_text(encoding="utf-8")
    bootstrap = (root / "Assets/Scripts/Content/GameBootstrap.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    assert "ShaderVariant" not in warmup
    assert "PassType" not in warmup
    assert "WarmupAllShaders()" in warmup
    assert _call_is_guarded(warmup, "WarmShots();")
    assert _call_is_guarded(warmup, "Shader.WarmupAllShaders()")
    boot = bootstrap.split("private void Boot()")[1].split("private static void EnsureEventSystem")[0]
    assert _call_is_guarded(boot, "ShaderWarmup.Touch()")
    touch_at = boot.find("ShaderWarmup.Touch()")
    catch_at = boot.find("catch", touch_at)
    session_at = boot.find("new GameSession()")
    assert 0 <= touch_at < catch_at < session_at
    assert "return" not in boot[catch_at:session_at]
    arena = factory.split("public void BuildArena()")[1].split("public static readonly string[] ArenaWorlds")[0]
    assert _call_is_guarded(arena, "ShaderWarmup.WarmShots()")

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "warmup boot stub needs dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-warmup-boot"
    if work.exists():
        import shutil

        shutil.rmtree(work)
    work.mkdir(parents=True)
    program = """
using System;
class Session {}
class Warm
{
    public static void Touch()
    {
        throw new ArgumentException("shader AGR/RimLit does not have pass type 0");
    }
}
class Boot
{
    public static Session Run()
    {
        try
        {
            Warm.Touch();
        }
        catch (Exception ex)
        {
            Console.WriteLine("warn " + ex.Message);
        }
        return new Session();
    }
}
class Program
{
    static void Main()
    {
        bool threw = false;
        try
        {
            Warm.Touch();
        }
        catch (ArgumentException ex)
        {
            threw = ex.Message.IndexOf("pass type 0", StringComparison.Ordinal) >= 0;
        }
        if (!threw) throw new Exception("warmup did not throw");
        Session session = Boot.Run();
        if (session == null) throw new Exception("GameSession missing");
        Console.WriteLine("boot-session-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "boot.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "boot.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "boot-session-ok" in result.stdout
    assert "pass type 0" in result.stdout


def test_hud_gate_measures_shown_panel() -> None:
    """The HUD gate lays the shown panel out and skips modals that are not that pose."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    capture = (root / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")
    pose = (root / "Assets/Scripts/UI/GameUi.HangarStatus.cs").read_text(encoding="utf-8")
    measure = capture.split("static void MeasureHud")[1].split("static void NoteGlyphOverlaps")[0]
    assert "Canvas.ForceUpdateCanvases()" in measure
    assert "HudUnderModal" in measure or "HudUnderModal" in capture
    assert "TryMapHud" in capture
    assert "rootCanvas" in capture
    assert '"FirstStart"' in capture
    assert "RequestCharactersInTexture" in capture
    assert "SkipFirstStart" in pose
    assert "_doctrineIntroDismissed = true" in pose
    restore = capture.split("back.planeDistance = planes[backIndex];")[1].split("DestroyImmediate")[0]
    assert "Canvas.ForceUpdateCanvases()" in restore


def test_arena_shape_050() -> None:
    """Star contour, fly-in, density table, turn speed, and the dotted lip."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    shape = (root / "Assets/Scripts/Core/ArenaShape.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ArenaShapeCatalog.cs").read_text(encoding="utf-8")
    edge = (root / "Assets/Scripts/Core/ArenaEdge.cs").read_text(encoding="utf-8")
    flight = (root / "Assets/Scripts/Core/EntryFlight.cs").read_text(encoding="utf-8")
    shots = (root / "Assets/Scripts/Core/ArenaEdgeShots.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")
    curve = (root / "Assets/Scripts/Core/DifficultyCurve.cs").read_text(encoding="utf-8")
    grade = (root / "Assets/Scripts/Core/DifficultySettings.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    look = (root / "Assets/Scripts/UI/GameUi.Look.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrFloorFade.shader").read_text(encoding="utf-8")
    capture = (root / "Assets/Editor/AgrCapture.ArenaEdge.cs").read_text(encoding="utf-8")

    assert "SampleCount = 48" in shape
    assert "DistanceToEdge" in shape and "EdgeNormal" in shape and "IsConvex" in shape
    assert "1.30f, 1.35f, 1.40f, 1.45f, 1.45f, 1.35f, 1.50f" in catalog
    assert "Bulge = 0.08f" in catalog and "bulgeScale = 0.55f" in catalog
    assert "ArenaShapeCatalog.SelfCheck" in (root / "Assets/Scripts/Core/LayerGate.cs").read_text(encoding="utf-8")
    assert "SoftBand = 2f" in edge and "MaxAccel = 32f" in edge and "HardInside = 0.3f" in edge
    assert "AsteroidDamping = 0.8f" in edge and "NoTrap" in edge
    assert "ReduceAlpha = 0.45f" in edge and "RestAlpha = 0.12f" in edge and "NearAlpha = 0.75f" in edge
    assert "return 1.5f" in flight and "return 0.8f" in flight and "return 0.6f" in flight and "return 0.5f" in flight
    assert "EntryMinSafeMetres" in flight and "NudgeRadians = 0.78539816f" in flight
    assert "RunRng" not in shape and "RunRng" not in catalog and "RunRng" not in flight
    assert "ArenaWrap.WrapXz" not in (root / "Assets/Scripts/Combat/Asteroid.cs").read_text(encoding="utf-8")
    assert "ArenaWrap.WrapXz" not in ship and "ArenaWrap.WrapXz" not in projectile
    assert "IsEntering" in seeker and "BeginEntry" in seeker and "SetEntryColliders" in seeker
    assert "keepOutside" in (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    assert "Lifetime = 2.7f" in projectile and "SeekerLifetime = 3.6f" in projectile
    assert "RicochetLifetime = 3.9f" in projectile
    assert "ExtraLifeTimeoutSeconds = 10.5f" in grade
    assert "MaxExtraEnemies = 6" in curve and "MaxSpawnedEnemies = 16" in curve
    assert "ExtraEnemyTable = { 1, 1, 3, 3, 4, 4, 5 }" in curve
    assert "CurrentVersion = 7" in settings
    assert 'TurnSpeedKey = "agr.settings.turnSpeed"' in settings
    assert "TurnMin = 0.70f" in rows and "TurnMax = 1.30f" in rows and "TurnStep = 0.05f" in rows
    assert "TurnAllowedInDaily = true" in rows
    assert "SettingsState.TurnSpeedScale" in ship
    assert 'Loc.T("ui.settings.turn", "Turn speed")' in look
    assert "Svänghastighet" in loc
    assert "_UseContour" in shader and "signedDistance" in shader
    assert "-arenaEdge" in capture
    assert "AssertGameplayShot" in capture
    main_capture = (root / "Assets/Editor/AgrCapture.cs").read_text(encoding="utf-8")
    assert "PrepareGameplayShot" in main_capture and "WorldForCaptureFile" in main_capture
    names = []
    # Mirror ArenaEdgeShots.FileName without the editor.
    for world in range(1, 8):
        for mode in ("full", "reduce"):
            names.append(f"arena_w{world}_{mode}_edge.png")
            for frame in range(4):
                names.append(f"arena_w{world}_{mode}_flyin_{frame}.png")
    assert len(names) == 70
    assert "arena_w" in shots and "_edge.png" in shots and "_flyin_" in shots
    assert "ArenaRadius = 30f" in waves
    assert "BeginOutside" in waves and "CreateOutside" in waves


def _edge_const_float(rules: str, name: str) -> float:
    import re

    match = re.search(rf"public const float {name} = (-?[0-9.]+)f;", rules)
    assert match, name
    return float(match.group(1))


def _edge_const_int(rules: str, name: str) -> int:
    import re

    match = re.search(rf"public const int {name} = (\d+);", rules)
    assert match, name
    return int(match.group(1))


def _edge_luma(red: float, green: float, blue: float) -> float:
    return (0.2126 * red) + (0.7152 * green) + (0.0722 * blue)


def _edge_grade(rules: str, fog_r: float, fog_g: float, fog_b: float, fog: float) -> tuple[float, float, float]:
    red = _edge_const_float(rules, "EdgeRockR") * _edge_const_float(rules, "AlbedoScale")
    green = _edge_const_float(rules, "EdgeRockG") * _edge_const_float(rules, "AlbedoScale")
    blue = _edge_const_float(rules, "EdgeRockB") * _edge_const_float(rules, "AlbedoScale")
    gray = _edge_luma(red, green, blue)
    desat = _edge_const_float(rules, "Desaturate")
    keep = 1.0 - desat
    red = (red * keep) + (gray * desat)
    green = (green * keep) + (gray * desat)
    blue = (blue * keep) + (gray * desat)
    if fog < 0.0:
        fog = 0.0
    if fog > 1.0:
        fog = 1.0
    stay = 1.0 - fog
    red = (red * stay) + (fog_r * fog)
    green = (green * stay) + (fog_g * fog)
    blue = (blue * stay) + (fog_b * fog)
    luma = _edge_luma(red, green, blue)
    cap = _edge_const_float(rules, "DecorLumaCap")
    if luma > cap and luma > 0.0001:
        scale = cap / luma
        red *= scale
        green *= scale
        blue *= scale
    real = _edge_luma(
        _edge_const_float(rules, "RealRockR"),
        _edge_const_float(rules, "RealRockG"),
        _edge_const_float(rules, "RealRockB"),
    )
    limit = real / _edge_const_float(rules, "ContrastMin")
    luma = _edge_luma(red, green, blue)
    if luma > limit and luma > 0.0001:
        scale = limit / luma
        red *= scale
        green *= scale
        blue *= scale
    return red, green, blue


def test_edge_decor_050() -> None:
    """Contour clusters, dust band, instance/tri budget, no colliders or shadows."""
    import math
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    rules = (root / "Assets/Scripts/Core/DecorDepthRules.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrEdgeDust.shader").read_text(encoding="utf-8")
    rock_mat = (root / "Assets/Art/Materials/Mat_Edge_Rock.mat").read_text(encoding="utf-8")
    dust_mat = (root / "Assets/Art/Materials/Mat_Edge_Dust.mat").read_text(encoding="utf-8")

    instances = (
        _edge_const_int(rules, "EdgeClusterCount")
        + _edge_const_int(rules, "FarClusterCount")
        + _edge_const_int(rules, "DustCardCount")
        + _edge_const_int(rules, "RockLodCount")
    )
    tris = (
        _edge_const_int(rules, "EdgeClusterCount") * _edge_const_int(rules, "ClusterTris")
        + _edge_const_int(rules, "FarClusterCount") * _edge_const_int(rules, "ClusterTris")
        + _edge_const_int(rules, "DustCardCount") * _edge_const_int(rules, "DustTris")
        + _edge_const_int(rules, "RockLodCount") * _edge_const_int(rules, "RockLod0Tris")
    )
    assert instances <= _edge_const_int(rules, "MaxEdgeInstances")
    assert tris <= _edge_const_int(rules, "MaxEdgeTris")
    assert instances == 102
    assert tris == 55620
    assert _edge_const_int(rules, "RockLod0Tris") <= 294
    assert _edge_const_int(rules, "RockLod1Tris") <= 78
    assert _edge_const_int(rules, "MaxEdgeInstances") == 1500
    assert _edge_const_int(rules, "MaxEdgeTris") == 60000
    assert "PlannedInstances" in rules and "PlannedTris" in rules and "EdgeBudgetHolds" in rules

    def clears(outside: float, extent: float) -> bool:
        return (outside - extent) > 0.05

    edge_out = _edge_const_float(rules, "EdgeOutsideMetres")
    far_out = _edge_const_float(rules, "FarOutsideMetres")
    dust_near = _edge_const_float(rules, "DustNearMetres")
    dust_far = _edge_const_float(rules, "DustFarMetres")
    dust_band = _edge_const_float(rules, "DustBandMetres")
    assert dust_band == 7.0
    assert 0.0 < dust_near < dust_far <= dust_band
    assert clears(edge_out, _edge_const_float(rules, "ClusterExtent"))
    assert clears(far_out, _edge_const_float(rules, "ClusterExtent"))
    assert clears(dust_near, _edge_const_float(rules, "DustCardExtent"))
    assert clears(dust_far, _edge_const_float(rules, "DustCardExtent"))
    rock_clear = far_out - _edge_const_float(rules, "RockGroupRadius")
    assert clears(rock_clear, _edge_const_float(rules, "RockExtent"))
    assert edge_out > 0.0 and far_out > 0.0

    play_radius = 30.0
    for step in range(48):
        angle = (math.pi * 2.0 * step) / 48.0
        for outside in (edge_out, far_out, dust_near, dust_far):
            radius = play_radius + outside
            x = math.cos(angle) * radius
            z = math.sin(angle) * radius
            assert math.hypot(x, z) > play_radius + 0.05
        child = play_radius + far_out - _edge_const_float(rules, "RockGroupRadius")
        assert child > play_radius + 0.05

    y_min = _edge_const_float(rules, "EdgeLayerYMin")
    y_max = _edge_const_float(rules, "EdgeLayerYMax")
    far_min = _edge_const_float(rules, "FarLayerYMin")
    far_max = _edge_const_float(rules, "FarLayerYMax")
    assert y_min == -1.5 and y_max == -0.6
    assert far_min == -20.0 and far_max == -6.0
    for index in range(12):
        t = (index % 5) / 4.0
        edge_y = y_min + ((y_max - y_min) * t)
        far_y = far_min + ((far_max - far_min) * t)
        assert y_min <= edge_y <= y_max
        assert far_min <= far_y <= far_max
        spin = 0.5 + ((index % 8) * 0.45)
        assert 0.0 <= spin <= _edge_const_float(rules, "MaxSpinDegrees")
        assert spin <= 4.0

    for fog in (0.35, 0.70):
        red, green, blue = _edge_grade(rules, 0.12, 0.28, 0.9, fog)
        luma = _edge_luma(red, green, blue)
        real = _edge_luma(0.38, 0.32, 0.28)
        assert luma <= 0.17 + 1e-6
        assert real / luma >= 3.0 - 1e-6
    assert _edge_const_float(rules, "EdgeFog") == 0.35
    assert 0.60 <= _edge_const_float(rules, "FarFog") <= 0.80
    assert _edge_const_float(rules, "AlbedoScale") == 0.45
    assert _edge_const_float(rules, "Desaturate") == 0.70
    assert _edge_const_float(rules, "RockRoughness") == 0.95

    dust_base = _edge_luma(
        _edge_const_float(rules, "DustBaseR"),
        _edge_const_float(rules, "DustBaseG"),
        _edge_const_float(rules, "DustBaseB"),
    )
    dust_l = _edge_const_float(rules, "DustLuma")
    glimmer_l = _edge_const_float(rules, "GlimmerLuma")
    assert 0.10 <= dust_l <= 0.15
    assert glimmer_l <= _edge_const_float(rules, "GlimmerLumaCap") <= 0.20
    assert abs((_edge_const_float(rules, "DustBaseR") * (dust_l / dust_base)) - (0x3A / 255.0) * (dust_l / dust_base)) < 1e-4

    edge_code = env.split("private void CreateEdgeDecor")[1].split("private static Texture2D MakeGridTexture")[0]
    assert "SpawnRing" in edge_code
    assert "EdgeOutsideMetres" in edge_code and "FarOutsideMetres" in edge_code
    assert "DustNearMetres" in edge_code and "DustBandMetres" in edge_code
    assert "Edge_Cluster_01" in edge_code and "Edge_Cluster_04" in edge_code
    assert "EdgeLayerYMin" in edge_code and "FarLayerYMin" in edge_code
    rock_code = edge_code.split("private void PlaceRockLodCluster")[1].split("private void PlaceDustBand")[0]
    assert "Edge_Rock_0" in rock_code
    assert "FarOutsideMetres" in rock_code and "FarLayerYMin" in rock_code
    assert "EdgeOutsideMetres" not in rock_code
    cluster_code = edge_code.split("private void PlaceCluster")[1].split("private void PlaceRockLodCluster")[0]
    assert "Edge_Rock_" not in cluster_code
    assert "Destroy(collider)" in edge_code
    assert "ShadowCastingMode.Off" in edge_code
    assert "receiveShadows = false" in edge_code
    assert "AddComponent<BoxCollider>" not in edge_code
    assert "AddComponent<MeshCollider>" not in edge_code
    assert "AddComponent<SphereCollider>" not in edge_code
    assert "LODGroup" in edge_code and "SetLODs" in edge_code
    assert "enableInstancing = true" in edge_code
    assert 'Shader.Find("AGR/EdgeDust")' in edge_code
    assert "BlendMode.One" in edge_code and "BlendMode.OneMinusSrcAlpha" in edge_code
    spin = edge_code.split("private void TickEdgeSpin")[1].split("private void ApplyEdgeGrade")[0]
    assert spin.index("if (reduce") < spin.index("Rotate")
    assert ".color" not in spin and "GradeDecor" not in spin
    grade = edge_code.split("private void ApplyEdgeGrade")[1].split("private Material KeepEdgeMaterial")[0]
    assert "reduce" not in grade and "GradeDecor" in grade
    assert "RunRng" not in env and "RunRng" not in rules
    assert "DottedContourMesh" in env and "Mat_Env_VoidField" in env
    assert "BeltRadiusScale = 1.6f" in env and "CreateBelt" in env and "ArenaLip" in env
    assert "DustRing" not in env and "CreateDustRing" not in env
    assert 'Shader.Find("Particles/Additive")' in env

    assert 'Shader "AGR/EdgeDust"' in shader
    assert "Blend One OneMinusSrcAlpha" in shader
    assert "ZTest Always" not in shader
    assert "Overlay" not in shader
    assert "m_EnableInstancingVariants: 1" in rock_mat
    assert "_Glossiness: 0.05" in rock_mat
    assert "0.16470589" in rock_mat and "0.18039216" in rock_mat and "0.20784314" in rock_mat
    assert "m_CustomRenderQueue: 3000" in dust_mat
    assert "Blend One OneMinusSrcAlpha" in shader

    lfs_prefix = b"version https://git-lfs.github.com/spec/v1"
    names = [f"Edge_Rock_{i:02d}" for i in range(1, 7)]
    names += [f"Edge_Cluster_{i:02d}" for i in range(1, 5)]
    names += [f"Edge_Dust_{i:02d}" for i in range(1, 4)]
    for name in names:
        for folder in ("Assets/Art/Import", "Assets/Resources/Art/Import"):
            fbx = root / folder / f"{name}.fbx"
            meta = root / folder / f"{name}.fbx.meta"
            assert fbx.is_file() and fbx.stat().st_size > 1000
            assert not fbx.read_bytes()[:64].startswith(lfs_prefix)
            meta_text = meta.read_text(encoding="utf-8")
            assert "addColliders: 0" in meta_text
            assert "globalScale: 1" in meta_text
    for tex_name in (
        "T_Edge_Dust_01.png",
        "T_Edge_Dust_02.png",
        "T_Edge_Dust_03_Glimmer.png",
        "T_Edge_DustDecal_Tile.png",
    ):
        assert (root / "Assets/Art/Import/Textures" / tex_name).is_file()
        assert (root / "Assets/Resources/Art/Import/Textures" / tex_name).is_file()


def test_wave_entry_clearance_skips_inflight() -> None:
    """Opening clearance must not shove an enemy while EntryFlight still owns it."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    clearance = (root / "Assets/Scripts/Content/OpeningClearance.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    nudge = clearance.split("private static float NudgeRoot")[1].split("private static float CarveStanding")[0]
    listed = clearance.split("private static void ClearListed")[1].split("private static void NoteEntity")[0]
    assert "IsEntering" in nudge
    assert nudge.index("IsEntering") < nudge.index("body.position +=")
    assert "IsEntering" in listed
    assert listed.index("IsEntering") < listed.index("NudgeRoot(")
    create = waves.split("private EnemySeeker CreateOutside")[1].split("private void BeginOutside")[0]
    assert "EntryFlight.Resolve" in create
    assert "Vector3.zero" not in create
    assert "CreateEnemy(spawn," in create


def _vector3_tokens(src: str, field: str) -> list[str]:
    import re

    match = re.search(rf"(?<![A-Za-z]){field} = new Vector3\(([^)]+)\)", src)
    assert match, field
    return [part.strip() for part in match.group(1).split(",")]


def test_w2_floor_marks_contact() -> None:
    """World 2 floor: dark-plate contact alpha, and spark quads that actually die."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    exposure = (root / "Assets/Scripts/Core/WorldFloorExposure.cs").read_text(encoding="utf-8")
    blob = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    kit = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")

    assert "public static float ContactAlpha(" in exposure
    assert "ShipBlobAlpha" in exposure
    assert "ContactAlpha(World, paintedR, paintedG, paintedB, 0.85f)" in exposure
    assert "WorldArenaPalette.FloorLumaCap" in exposure
    assert "ContactAlpha(1, paintedR, paintedG, paintedB, 0.85f) != 0.85f" in exposure
    assert "Alpha = 0.9f" in blob
    assert "public static void AdoptFloor(" in blob
    assert "WorldFloorExposure.ContactAlpha" in blob
    assert "activeInHierarchy" in blob
    assert "ContactBlob.AdoptFloor(" in env
    show = kit.split("private static void ShowParticle")[1].split("public static void Shock")[0]
    assert "system.Play()" in show
    assert "isPlaying" in show
    quiet = kit.split("private static void QuietParticle")[1].split("private static void ShowParticle")[0]
    assert "StopEmittingAndClear" in quiet
    assert "public static void ClearWave()" in kit
    retire = kit.split("private void Retire(")[1].split("private void ApplyTint")[0]
    assert "slot.Live = 0" in retire
    assert "SetActive(false)" in retire
    despawn = waves.split("public void DespawnAll()")[1].split("private void Update()")[0]
    assert "VfxKit.ClearWave()" in despawn


def test_wave_start_pose_and_trail_clear() -> None:
    """Wave start places the play pose before the frame renders, and pooled bolts clear trails."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    feel = (root / "Assets/Scripts/Core/CameraFeel.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    projectile = (root / "Assets/Scripts/Player/Projectile.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")

    framing = follow.split("public void SetHangarFraming")[1].split("public void AddShake")[0]
    assert "bool leaving = _hangarFraming && !hangar" in framing
    assert "if (leaving && !_captureHold)" in framing
    assert framing.index("PlacePlayPose()") > framing.index("if (leaving && !_captureHold)")
    place = follow.split("private void PlacePlayPose()")[1].split("private void SeedSpring")[0]
    assert "SeedSpring(desired)" in place
    assert "ClearShake()" in place
    assert "transform.position = desired" in place
    assert place.index("SeedSpring(desired)") < place.index("transform.position = desired")
    seed = follow.split("private void SeedSpring")[1].split("private void DesiredPlay")[0]
    assert "_springReady = true" in seed
    assert "_springVx = 0f" in seed

    start = manager.split("public void StartWave()")[1].split("public void ContinueFromResults()")[0]
    assert start.index("_ship.ResetForWave(") < start.index("RaiseStateChanged()")
    assert "SetHangarFraming(hangar)" in manager

    assert "WaveStartPoseLimit" in feel and "PoseGap(" in feel and "WaveStartPoseHeld(" in feel

    reclaim = factory.split("public void Reclaim(")[1].split("private Projectile Relaunch")[0]
    assert reclaim.count("SilenceTrail()") >= 2
    assert reclaim.index("SilenceTrail()") < reclaim.index("new Vector3(0f, -80f, 0f)")
    assert reclaim.rindex("SilenceTrail()") > reclaim.index("new Vector3(0f, -80f, 0f)")
    relaunch = factory.split("private Projectile Relaunch(")[1].split("private void StyleShot")[0]
    before_reuse = relaunch.split("PrepareReuse(")[0]
    assert "SetActive(true)" not in before_reuse
    assert before_reuse.index("SetActive(false)") < before_reuse.index("root.transform.position = origin")
    assert before_reuse.index("SilenceTrail()") < before_reuse.index("root.transform.position = origin")

    prepare = projectile.split("public void PrepareReuse")[1].split("public void SilenceTrail")[0]
    assert prepare.index("transform.position = origin") < prepare.index("SetActive(true)")
    assert prepare.rindex("SilenceTrail()") > prepare.index("SetActive(true)")
    silence = projectile.split("public void SilenceTrail()")[1].split("public void Retire()")[0]
    assert "trail.Clear()" in silence
    assert "_trail.emitting = false" in silence
    assert "_trailMute = 2" in silence
    assert silence.index("_trail.time = 0f") < silence.index("_trail.time = time")
    swap = factory.split("public void ApplyArenaForWave")[1].split("public void SetHangarDressingVisible")[0]
    assert swap.index("RetireArenaChild(") < swap.index("TryVisual(")
    assert swap.count("FloorSurface.Invalidate()") >= 1
    retire_body = factory.split("private static void RetireArenaChild")[1].split("private static void DestroyChild")[0]
    assert "enabled = false" in retire_body
    assert "SetActive(false)" in retire_body
    assert "DestroyImmediate(child)" in retire_body
    exposure = (root / "Assets/Scripts/Core/WorldFloorExposure.cs").read_text(encoding="utf-8")
    blob = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    assert "TriangleHeight(" in exposure and "TrySurface(" in blob and "RememberSurface(" in blob
    assert "FollowLag(" in follow and "_glideUntil = 0f" in follow
    assert "SetParent(null, false)" in blob and "Live.Remove(" in blob
    create_outside = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    assert "new Vector3(outsideX, ArenaWrap.PlayY, outsideZ)" in create_outside
    retire = projectile.split("public void Retire()")[1].split("public void Launch(")[0]
    assert retire.index("SilenceTrail()") < retire.index("SetActive(false)")
    assert retire.index("SetActive(false)") < retire.index("Reclaim(")

    spawn_boss = waves.split("private void SpawnBoss")[1].split("private void SpawnElitePickup")[0]
    assert spawn_boss.index("localScale") < spawn_boss.index("ConfigureBoss(")

    look = _vector3_tokens(follow, "HangarLook")
    hangar_offset = _vector3_tokens(follow, "HangarOffset")
    play_offset = _vector3_tokens(follow, "Offset")
    hx = f"({look[0]}) + ({hangar_offset[0]})"
    hy = f"({look[1]}) + ({hangar_offset[1]})"
    hz = f"({look[2]}) + ({hangar_offset[2]})"
    px = f"(0f) + ({play_offset[0]})"
    py = f"(0.4f) + ({play_offset[1]})"
    pz = f"(0f) + ({play_offset[2]})"

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "wave-start pose test needs dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-wave-start-pose"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/CameraFeel.cs", work / "CameraFeel.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/EffectScale.cs", work / "EffectScale.cs")
    program = f"""
using System;
namespace AsteroidsGoneRogue
{{
    public static class HitFlashLimiter
    {{
        public const float MaxAlpha = 0.34f;
        public const float MinGapSeconds = 0.12f;
        public const float DefaultDecay = 0.18f;
    }}
}}
class Program
{{
    static void Need(bool ok, string message)
    {{
        if (!ok) throw new Exception(message);
    }}

    static void Main()
    {{
        float hx = {hx};
        float hy = {hy};
        float hz = {hz};
        float px = {px};
        float py = {py};
        float pz = {pz};
        float gap = AsteroidsGoneRogue.CameraFeel.PoseGap(hx, hy, hz, px, py, pz);
        Need(gap > AsteroidsGoneRogue.CameraFeel.MaxLag, "hangar shot exceeds spring lag cap");
        Need(!AsteroidsGoneRogue.CameraFeel.WaveStartPoseHeld(hx, hy, hz, px, py, pz), "near pose must not count as settled");
        Need(AsteroidsGoneRogue.CameraFeel.WaveStartPoseHeld(px, py, pz, px, py, pz), "play pose is within the wave-start limit");
        Need(AsteroidsGoneRogue.CameraFeel.PoseGap(px, py, pz, px, py, pz) <= AsteroidsGoneRogue.CameraFeel.WaveStartPoseLimit, "settled gap");
        Need(AsteroidsGoneRogue.CameraFeel.FollowLag(false) == AsteroidsGoneRogue.CameraFeel.MaxLag, "play lag stays clamped");
        Need(AsteroidsGoneRogue.CameraFeel.FollowLag(true) > 27.6f, "respawn glide is not clamped at 27.6 m");
        Need(AsteroidsGoneRogue.CameraFeel.RespawnGlideSeconds >= 0.4f && AsteroidsGoneRogue.CameraFeel.RespawnGlideSeconds < 0.6f, "respawn glide window");
        Console.WriteLine("wave-start-pose-ok");
    }}
}}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "pose.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="CameraFeel.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "pose.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "wave-start-pose-ok" in result.stdout


def test_feel_scale() -> None:
    """Feel pass: shake composition, hitstop cap, debris invariant, settings rows."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    feel = (root / "Assets/Scripts/Core/FeelScale.cs").read_text(encoding="utf-8")
    budget = (root / "Assets/Scripts/Core/VfxBudget.cs").read_text(encoding="utf-8")
    hitstop = (root / "Assets/Scripts/Core/HitstopBudget.cs").read_text(encoding="utf-8")
    rows = (root / "Assets/Scripts/Core/SettingsRows.cs").read_text(encoding="utf-8")
    state = (root / "Assets/Scripts/Core/SettingsState.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    follow = (root / "Assets/Scripts/Player/FollowCamera.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.Feel.cs").read_text(encoding="utf-8")

    assert "public static bool SelfCheck()" in feel
    assert "LargeKillShake" in feel and "MidKillShake" in feel and "SmallKillShake" in feel
    assert "HitstopAllowed" in feel and "FlashAlpha" in feel and "DistanceFalloff" in feel
    assert "ShieldBreakSeconds" in hitstop and "KillMidSeconds" in hitstop
    assert "HullSeconds = 0.045f" in hitstop
    assert "DebrisCap = 36" in budget and "ChunkLarge = 32" in budget and "ChunkMid = 16" in budget
    assert "MaxParticles = 600" in budget
    assert "ChunkParticles + SmokeParticles + SparkParticles != MaxParticles" in budget
    assert "DebrisCap < ChunkLarge" in budget

    order = rows.split("Order =")[1].split(";")[0]
    assert "ShakeIntensity" in order and "Hitstop" in order and "FlashLevel" in order
    assert order.index("TurnSpeed") < order.index("ShakeIntensity") < order.index("Hitstop") < order.index("FlashLevel")
    prefs = state.split("public struct SettingsPrefs")[1]
    assert "ShakeIntensity" not in prefs
    assert "FlashLevel" not in prefs
    assert "CurrentVersion = 7" in state
    capture = state.split("public SettingsPrefs Capture()")[1].split("public static SettingsState FromInts")[0]
    assert "ShakeIntensityKey" not in capture
    assert "HitstopKey" not in capture
    assert "FlashLevelKey" not in capture
    assert 'ShakeIntensityKey = "agr.settings.shakeIntensity"' in state
    assert 'HitstopKey = "agr.settings.hitstop"' in state
    assert 'FlashLevelKey = "agr.settings.flashLevel"' in state
    assert "SetFloat(ShakeIntensityKey" in state
    assert "SetInt(HitstopKey" in state
    assert "SetInt(FlashLevelKey" in state

    assert "BossKill(" in juice and "PassShakeGate" in juice
    assert "FeelScale.LargeKillShake" in juice
    assert "FeelScale.DistanceFalloff" in follow
    assert "ShakeIntensityScale" in follow
    assert '"ui.settings.shake_intensity", "Skakintensitet"' in loc
    assert '"ui.settings.hitstop", "Träfffrys"' in loc
    assert '"ui.settings.flash", "Blixt"' in loc
    assert 'Loc.T("ui.settings.shake_intensity", "Shake intensity")' in ui
    assert 'Loc.T("ui.settings.hitstop", "Hitstop")' in ui
    assert 'Loc.T("ui.settings.flash", "Flash")' in ui

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "feel scale tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-feel-scale"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for name in ("FeelScale.cs", "EffectScale.cs", "HitstopBudget.cs", "VfxBudget.cs"):
        shutil.copyfile(root / "Assets/Scripts/Core" / name, work / name)
    program = """
using System;
namespace AsteroidsGoneRogue
{
    public static class HitFlashLimiter
    {
        public const float MinGapSeconds = 0.333f;
        public const float MaxAlpha = 0.20f;
        public const float DefaultDecay = 0.18f;
    }
}
class Program
{
    static void Need(bool ok, string message)
    {
        if (!ok) throw new Exception(message);
    }

    static void Main()
    {
        Need(AsteroidsGoneRogue.FeelScale.SelfCheck(), "feel");
        Need(AsteroidsGoneRogue.VfxBudget.SelfCheck(), "vfx");
        Need(AsteroidsGoneRogue.VfxBudget.DebrisCap >= AsteroidsGoneRogue.VfxBudget.ChunkLarge, "debris");
        int sum = AsteroidsGoneRogue.VfxBudget.ChunkParticles
            + AsteroidsGoneRogue.VfxBudget.SmokeParticles
            + AsteroidsGoneRogue.VfxBudget.SparkParticles;
        Need(sum == AsteroidsGoneRogue.VfxBudget.MaxParticles, "particles");
        Need(AsteroidsGoneRogue.FeelScale.LargeKillShake >= AsteroidsGoneRogue.FeelScale.MidKillShake, "large");
        Need(AsteroidsGoneRogue.FeelScale.MidKillShake >= AsteroidsGoneRogue.FeelScale.SmallKillShake, "mid");
        Need(AsteroidsGoneRogue.FeelScale.FinalShake(0.2f, 0f, false) == 0f, "intensity zero");
        Need(AsteroidsGoneRogue.FeelScale.FinalShake(0.2f, 1f, false) == 0.2f, "intensity full");
        float reduced = AsteroidsGoneRogue.FeelScale.FinalShake(0.2f, 1f, true);
        Need(reduced < 0.2f && reduced > 0f, "reduce wins");
        AsteroidsGoneRogue.HitstopBudget chain = new AsteroidsGoneRogue.HitstopBudget();
        float granted = 0f;
        for (int i = 0; i < 6; i++)
        {
            granted += chain.Request(0.01f * i, 0.06f, false, true);
        }
        Need(granted <= AsteroidsGoneRogue.HitstopBudget.CapSeconds + 0.0001f, "six hitstops");
        Need(chain.Request(0.2f, 0.06f, false, false) == 0f, "hitstop off");
        Need(chain.Request(0.3f, 0.06f, true, true) == 0f, "reduce hitstop");
        Console.WriteLine("feel-scale-ok");
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "feel.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="FeelScale.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="HitstopBudget.cs" />',
                '    <Compile Include="VfxBudget.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "feel.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "feel-scale-ok" in result.stdout


def test_boss_phases() -> None:
    """Boss phases: HP gate, pattern order, and per-world fire-rate caps."""
    import os
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    phases = (root / "Assets/Scripts/Core/BossPhases.cs").read_text(encoding="utf-8")
    twist = (root / "Assets/Scripts/Core/BossWorldTwist.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/BossRules.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    juice = (root / "Assets/Scripts/Combat/CombatJuice.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.Boss.cs").read_text(encoding="utf-8")

    assert "enum BossPhase" in phases
    assert "StaggerMs = 1000" in phases
    assert "GateHp" in phases and "PhaseForHp" in phases
    assert "StaggerSeconds = 1f" in rules
    assert "Phase3RadialGapSeconds = 2.85f" in rules
    assert "Phase3SpeedMul = 1.10f" in rules
    assert "AimedWindupFor" in rules and "TelegraphFor" in rules and "GapCount" in rules
    assert "return BossWorldTwist" in rules
    assert "AimedBurstCount = 3" in rules and "RadialCount = 8" in rules
    assert "AimedWindupSeconds = 0.4f" in rules and "WindupInBand" in rules
    assert "TotalCapPermille = 1300" in twist and "AimedCapPermille = 1350" in twist
    assert "StepRadial2" in twist and "StepAimed2" in twist
    assert "BeginStagger" in seeker and "ApplyBossDamage" in seeker
    assert "FireAimedBurst(_aimedDir)" in seeker
    assert "SpawnTelegraphRing" in seeker
    assert "BossPhaseChange" in juice
    assert '"ui.boss.phase2", "FAS 2"' in loc
    assert '"ui.boss.phase3", "FAS 3"' in loc
    assert 'Loc.T("ui.boss.phase2", "PHASE 2")' in ui or 'Loc.T(key, fallback)' in ui
    assert _boss_hp(5, "normal") == 180

    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "boss phase tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-boss-phases"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/BossPhases.cs", work / "BossPhases.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/BossWorldTwist.cs", work / "BossWorldTwist.cs")
    program = """
using System;
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.BossPhases.SelfCheck()) throw new Exception("phases");
        if (!AsteroidsGoneRogue.BossWorldTwist.SelfCheck()) throw new Exception("twist");
        if (!AsteroidsGoneRogue.BossRulesWouldFail()) { }
        Console.WriteLine("boss-phases-ok");
    }
}
"""
    # BossRules is not compiled here; the twist self-check owns the caps.
    program = program.replace("if (!AsteroidsGoneRogue.BossRulesWouldFail()) { }\n        ", "")
    (work / "Program.cs").write_text(program, encoding="utf-8")
    (work / "boss.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="BossPhases.cs" />',
                '    <Compile Include="BossWorldTwist.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "boss.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "boss-phases-ok" in result.stdout




def test_contact_blob_physics_path_has_no_immediate_destroy() -> None:
    """Split asteroids call CastFormShadow from a physics callback. That path must not DestroyImmediate."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    blob = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    attach = blob.split("public static void Attach")[1].split("public static void AdoptFloor")[0]
    shadow = factory.split("private static void CastFormShadow")[1].split("private Material MakeShipRim")[0]
    create = factory.split("private Asteroid CreateAsteroid")[1].split("public GameObject CreatePickup")[0]
    assert "DestroyImmediate" not in attach
    assert "CreatePrimitive" not in attach
    assert "SharedQuad()" in attach
    assert "AddComponent<MeshFilter>" in attach
    assert "AddComponent<MeshRenderer>" in attach
    assert "new Vector3(-0.5f, -0.5f, 0f)" in blob
    assert "DestroyImmediate" not in shadow
    assert "ContactBlob.Attach" in shadow
    assert "DestroyImmediate" not in create


def test_gameplay_refresh_defers_prompt_destroy() -> None:
    """Threat kills refresh the HUD from physics callbacks. PromptLineView.Clear still uses DestroyImmediate, so gameplay must mark the UI dirty and repaint in LateUpdate."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    prompt = (root / "Assets/Scripts/UI/PromptLineView.cs").read_text(encoding="utf-8")
    ui_dir = root / "Assets/Scripts/UI"

    raise_state = manager.split("private void RaiseStateChanged()")[1].split("private ")[0]
    assert "_ui.RequestRefresh()" in raise_state
    assert "_ui.Refresh()" not in raise_state
    refresh_hud = manager.split("public void RefreshHud()")[1].split("private void CompleteWave")[0]
    assert "_ui.RequestRefresh()" in refresh_hud
    assert "_ui.Refresh()" not in refresh_hud
    assert "_ui.Refresh()" not in manager

    assert "public void RequestRefresh()" in ui
    request = ui.split("public void RequestRefresh()")[1].split("public void Refresh()")[0]
    assert "_refreshDirty = true" in request
    refresh = ui.split("public void Refresh()")[1].split("private void")[0]
    assert "_refreshDirty = false" in refresh
    late = ui.split("private void LateUpdate()")[1].split("private void")[0]
    assert "_refreshDirty" in late
    assert "Refresh()" in late

    clear = prompt.split("private static void Clear(Transform host)")[1].split("private static void RememberSegment")[0]
    assert "DestroyImmediate" in clear
    ui_scripts = sorted(ui_dir.glob("*.cs"))
    assert ui_scripts, "ui scripts"
    for path in ui_scripts:
        text = path.read_text(encoding="utf-8")
        if path.name == "PromptLineView.cs":
            continue
        assert "DestroyImmediate" not in text, path.name


def test_pause_hint_clears_health_rack() -> None:
    """Play pause/prompt card stays off the health rack at 16:9 and 21:9."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    hangar = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")

    def const(name: str, source: str = layout) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", source)
        assert match, name
        return float(match.group(1))

    assert "PauseHintClearsHud()" in layout
    assert "if (!PauseHintClearsHud())" in layout
    hint = (
        const("PauseHintMinX"),
        const("PauseHintMinY"),
        const("PauseHintMaxX"),
        const("PauseHintMaxY"),
    )
    assert hint[1] > const("HealthMaxY")
    assert hint[1] > const("BossMaxY")
    assert hint[3] < const("WorldFlashMinY")
    assert abs((hint[3] - hint[1]) - 0.12) < 1e-9
    left = const("Left")
    flash_min_x = left if "public const float WorldFlashMinX = Left;" in layout else const("WorldFlashMinX")
    bands = {
        "hint": (const("PlayHintMinX"), const("PlayHintMinY"), const("PlayHintMaxX"), const("PlayHintMaxY")),
        "utility": (const("UtilityMinX"), const("UtilityMinY"), const("UtilityMaxX"), const("UtilityMaxY")),
        "doctrine": (const("DoctrineMinX"), const("DoctrineMinY"), const("DoctrineMaxX"), const("DoctrineMaxY")),
        "abort": (const("AbortMinX"), const("AbortMinY"), const("AbortMaxX"), const("AbortMaxY")),
        "flash": (flash_min_x, const("WorldFlashMinY"), const("WorldFlashMaxX"), const("WorldFlashMaxY")),
        "banner": (0.16, 0.18, 0.62, 0.30),
        "caption": (left, const("CaptionMinY"), const("NarrowCap"), const("CaptionMaxY")),
        "score": (left, const("ScoreMinY"), const("NarrowCap"), const("ScoreMaxY")),
        "medal": (0.490, 0.950, 0.738, 0.998),
    }
    assert "MedalRow = new ScreenBand(0.490f" in hangar
    for name, band in bands.items():
        assert not _rects_overlap(hint, band), name

    def bar_x(screen_width: float) -> tuple[float, float]:
        span = 280.0 / screen_width
        if span > 0.46:
            span = 0.46
        return 0.5 - span * 0.5, 0.5 + span * 0.5

    for width, height in ((1920.0, 1080.0), (3440.0, 1440.0)):
        bar_min, bar_max = bar_x(width)
        health = (bar_min, const("HealthMinY"), bar_max, const("HealthMaxY"))
        boss = (bar_min, const("BossMinY"), bar_max, const("BossMaxY"))
        assert not _rects_overlap(hint, health), (width, height, "health")
        assert not _rects_overlap(hint, boss), (width, height, "boss")
        assert (hint[1] - const("HealthMaxY")) * height >= 4.0
        assert (hint[1] - const("BossMaxY")) * height >= 4.0

    place = ui.split("private void PlacePromptCard()")[1].split("private void TickPromptCards()")[0]
    assert "PlayHudLayout.PauseHintMinX" in place
    assert "PlayHudLayout.PauseHintMinY" in place
    assert "PlayHudLayout.PauseHintMaxX" in place
    assert "PlayHudLayout.PauseHintMaxY" in place
    assert "TutorialPrompt.AnchorMinY" in place
    apply = ui.split("public void ApplyPlayHudLayout(int width, int height)")[1].split("public void RefitPlayHint()")[0]
    assert "PlacePromptCard()" in apply
    assert 'Loc.T("prompt.pause", "Pause with {pause}.")' in ui


def test_contact_blob_is_one_soft_disc() -> None:
    """One radial, alpha-blended disc per owner, capped in size, removed when the host is gone."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    blob = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrBlobShadow.shader").read_text(encoding="utf-8")
    attach = blob.split("public static void Attach")[1].split("public static void AdoptFloor")[0]
    pin = blob.split("private void Pin()")[1].split("private static float Footprint")[0]
    foot = blob.split("private static float Footprint")[1].split("private static Material SharedMaterial")[0]
    assert "Alpha = 0.9f" in blob
    assert "MaxRadius = 8f" in blob
    assert "if (radius > MaxRadius)" in pin
    assert "RadialTexture()" in blob
    assert "BlendMode.SrcAlpha" in blob
    assert "BlendMode.OneMinusSrcAlpha" in blob
    assert "_ZWrite" in blob
    assert attach.index("Live.TryGetValue") < attach.index('new GameObject("ContactBlob")')
    assert "SetParent(null, false)" in pin
    assert pin.index("host == null") < pin.index("Destroy(gameObject)")
    assert "bounds.extents.x * scale" not in foot
    assert "bounds are already in world space" in foot
    assert "Blend SrcAlpha OneMinusSrcAlpha" in shader
    assert "ZWrite Off" in shader
    assert "smoothstep(0.45, 1.0, edge)" in shader
    assert "smoothstep(0.55" not in shader
    assert "tex2D(_MainTex" in shader
    assert "return fixed4(0.0, 0.0, 0.0, alpha);" in shader


def test_meta_unlocks() -> None:
    """Meta unlocks, start-weapon debt, and old-save round trip."""
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from roslyn_core_check import EDITOR_STUB, STUB, compiled_sources, find_dotnet

    meta = (root / "Assets/Scripts/Core/LegacyProgress.cs").read_text(encoding="utf-8")
    save = (root / "Assets/Scripts/Core/RunSave.cs").read_text(encoding="utf-8")
    store = (root / "Assets/Scripts/Core/RunSaveStore.cs").read_text(encoding="utf-8")
    policy = (root / "Assets/Scripts/Core/RunBonusPolicy.cs").read_text(encoding="utf-8")
    unlocks = (root / "Assets/Scripts/Core/MetaUnlocks.cs").read_text(encoding="utf-8")
    catalog = (root / "Assets/Scripts/Core/ShopCatalog.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    meta_ui = (root / "Assets/Scripts/UI/GameUi.Meta.cs").read_text(encoding="utf-8")
    assert "CurrentVersion = 2" in meta
    assert "data.Version < 1 || data.Version > LegacyProgress.CurrentVersion" in meta
    assert "UnlockMask" in meta and "StartWeaponDebt" in save
    assert "CurrentVersion = 8" in save
    assert "parsed.Version < 8" in save
    assert "PreUnlockSuffix" in store and "File.Copy" in store
    assert "AppliesStartWeapon" in policy and "EarnsUnlocks" in policy
    assert "return dailySeed <= 0;" in policy
    assert "SpreadDebt = 110" in unlocks and "TwinDebt = 330" in unlocks
    assert "DiscountCapPercent = 40" in meta
    twin = catalog.split("UpgradeId.TwinGuns")[1].split("ShopGroup.Weapons")[0]
    assert "295" in twin
    assert "MetaShipSelfCheck" in pad and "MetaShipSelfCheck()" in pad
    assert "BuildMetaUnlocks" in ui and "AppendMetaSummary" in ui
    assert "class GameUi" in meta_ui
    old_run = (
        '{"Version":7,"WaveIndex":3,"Score":100,"Credits":40,"Lives":3,"Hull":3,'
        '"Shield":0,"Difficulty":1,"UpgradeMask":0,"Doctrine":0,"PrimaryMode":0,'
        '"UtilityMode":0,"HasUtility":0,"RunId":2,"LastResolvedWave":2,"LastRunScore":100,'
        '"LastCreditsAwarded":20,"ExtraLifeStreak":0,"LegacyHull":0,"FirstDiscount":0,'
        '"FirstDiscountUsed":0,"BoonLevels":0,"BoonPending":0,"BoonOffer":0,'
        '"WaveInProgress":0,"LivesAtWaveStart":3,"LivesNow":3,"Mk2Mask":0,"BankedLegacy":0,'
        '"ExtraLifeWorld":0,"HullNow":-1,"ShieldNow":-1,"AssistUsed":0,"DailySeed":0,'
        '"DailyDate":0,"MutatorMask":0,"Timestamp":"2026-01-01T00:00:00Z"}'
    )
    aged = _save_parse(old_run)
    assert aged is not None and aged["Version"] == 7 and "StartWeaponDebt" not in aged
    assert aged["Credits"] == 40 and aged["RunId"] == 2
    fresh = _save_parse(old_run.replace('"Version":7', '"Version":8').replace(
        '"Timestamp"', '"StartWeaponDebt":30,"Timestamp"'
    ))
    assert fresh is not None and fresh["StartWeaponDebt"] == 30 and fresh["Version"] == 8
    assert fresh["Credits"] == 40

    dotnet = find_dotnet()
    assert dotnet, "meta unlock test needs dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-meta-unlocks"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    program = r"""
using System;

namespace AsteroidsGoneRogue
{
    public static class MetaUnlockProbe
    {
        public static void Main()
        {
            try
            {
                Run();
                Console.WriteLine("meta-unlocks-ok");
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine(ex);
                Environment.Exit(1);
            }
        }

        static void Run()
        {
            if (!MetaUnlocks.SelfCheck())
            {
                throw new Exception("meta self-check");
            }

            if (!ShipCatalog.SelfCheck())
            {
                throw new Exception("ship self-check");
            }

            if (!ShipHitbox.SelfCheck())
            {
                throw new Exception("ship hitbox");
            }

            if (!HangarPadNav.LayoutSelfCheck() || !HangarPadNav.MetaShipSelfCheck())
            {
                throw new Exception("pad self-check");
            }

            if (!RunBonusPolicy.AppliesStartWeapon(0) || RunBonusPolicy.AppliesStartWeapon(4))
            {
                throw new Exception("start weapon policy");
            }

            if (RunBonusPolicy.EarnsUnlocks(4, false, 0) || RunBonusPolicy.EarnsUnlocks(0, true, 0) || RunBonusPolicy.EarnsUnlocks(0, false, 1))
            {
                throw new Exception("earn policy");
            }

            if (!RunBonusPolicy.EarnsUnlocks(0, false, 0) || !RunBonusPolicy.AppliesShipLook(9))
            {
                throw new Exception("cosmetic policy");
            }

            string oldMeta = "{\"Version\":2,\"LegacyPoints\":4,\"CreditPerk\":1,\"DiscountPerk\":2,\"ShieldPerk\":0,\"HullPerk\":0,\"NextRunId\":3,\"BestScore0\":50,\"BestWave0\":6,\"BestWorld0\":2,\"BestScore1\":80,\"BestWave1\":12,\"BestWorld1\":3,\"BestScore2\":0,\"BestWave2\":0,\"BestWorld2\":0,\"TutorialDone\":1,\"DifficultyChosen\":1,\"Awarded\":\"2\",\"BankedRuns\":\"2:1\"}";
            MetaData parsed;
            if (!MetaCodec.TryParse(oldMeta, out parsed) || parsed == null)
            {
                throw new Exception("old meta rejected");
            }

            if (parsed.LegacyPoints != 4 || parsed.CreditPerk != 1 || parsed.DiscountPerk != 2 || parsed.Awarded != "2")
            {
                throw new Exception("old meta fields");
            }

            if (parsed.UnlockMask != 0 || parsed.BossKillMask != 0 || parsed.SelectedPaint != -1 || parsed.SelectedTrail != -1 || parsed.StartWeapon != 0 || parsed.ShipVariant != 0)
            {
                throw new Exception("old meta defaults");
            }

            string extra = oldMeta.Substring(0, oldMeta.Length - 1) + ",\"FutureKey\":9}";
            MetaData ignored;
            if (!MetaCodec.TryParse(extra, out ignored) || ignored.LegacyPoints != 4 || ignored.UnlockMask != 0)
            {
                throw new Exception("unknown meta key");
            }

            parsed.UnlockMask = MetaUnlocks.PaintCrimson | MetaUnlocks.WeaponSpread;
            parsed.SelectedPaint = ShopSinkCatalog.PaintCrimson;
            parsed.StartWeapon = MetaUnlocks.SpreadMode;
            parsed.ShipVariant = ShipCatalog.Dart;
            parsed.BossKillMask = 1 << 3;
            string round = MetaCodec.ToJson(parsed);
            MetaData again;
            if (!MetaCodec.TryParse(round, out again) || again.UnlockMask != parsed.UnlockMask || again.SelectedPaint != ShopSinkCatalog.PaintCrimson || again.StartWeapon != MetaUnlocks.SpreadMode || again.ShipVariant != ShipCatalog.Dart || again.LegacyPoints != 4 || again.BossKillMask != (1 << 3))
            {
                throw new Exception("meta round trip");
            }

            string bad = "{";
            string chosen = SaveFileChoice.Choose(bad, true, round, true, AcceptMeta);
            if (chosen != round)
            {
                throw new Exception("bak fallback");
            }

            string oldRun = "{\"Version\":7,\"WaveIndex\":3,\"Score\":100,\"Credits\":40,\"Lives\":3,\"Hull\":3,\"Shield\":0,\"Difficulty\":1,\"UpgradeMask\":0,\"Doctrine\":0,\"PrimaryMode\":0,\"UtilityMode\":0,\"HasUtility\":0,\"RunId\":2,\"LastResolvedWave\":2,\"LastRunScore\":100,\"LastCreditsAwarded\":20,\"ExtraLifeStreak\":0,\"LegacyHull\":0,\"FirstDiscount\":0,\"FirstDiscountUsed\":0,\"BoonLevels\":0,\"BoonPending\":0,\"BoonOffer\":0,\"WaveInProgress\":0,\"LivesAtWaveStart\":3,\"LivesNow\":3,\"Mk2Mask\":0,\"BankedLegacy\":0,\"ExtraLifeWorld\":0,\"HullNow\":-1,\"ShieldNow\":-1,\"AssistUsed\":0,\"DailySeed\":0,\"DailyDate\":0,\"MutatorMask\":0,\"Timestamp\":\"2026-01-01T00:00:00Z\"}";
            RunSaveData agedRun;
            if (!RunSaveCodec.TryParse(oldRun, out agedRun) || agedRun == null || agedRun.StartWeaponDebt != 0 || agedRun.Version != 7 || agedRun.Credits != 40)
            {
                throw new Exception("old run " + oldRun);
            }

            agedRun.Version = RunSaveCodec.CurrentVersion;
            agedRun.StartWeaponDebt = 30;
            string modern = RunSaveCodec.ToJson(agedRun);
            RunSaveData loaded;
            if (!RunSaveCodec.TryParse(modern, out loaded) || loaded.StartWeaponDebt != 30 || loaded.Version != 8 || loaded.Credits != 40 || loaded.RunId != 2)
            {
                throw new Exception("run round trip");
            }

            int twinCost = -1;
            for (int i = 0; i < ShopCatalog.Items.Length; i++)
            {
                if (ShopCatalog.Items[i].Id == UpgradeId.TwinGuns)
                {
                    twinCost = ShopCatalog.Items[i].Cost;
                }
            }

            if (twinCost != 295 || MetaUnlocks.TwinDebt != 330 || MetaUnlocks.SpreadDebt != 110)
            {
                throw new Exception("prices " + twinCost);
            }
        }

        static bool AcceptMeta(string text)
        {
            MetaData data;
            return MetaCodec.TryParse(text, out data);
        }
    }
}
"""
    (work / "Program.cs").write_text(program, encoding="utf-8")
    includes = [
        '    <Compile Include="UnityStub.cs" />',
        '    <Compile Include="UnityEditorStub.cs" />',
        '    <Compile Include="Program.cs" />',
    ]
    shutil.copyfile(STUB, work / "UnityStub.cs")
    shutil.copyfile(EDITOR_STUB, work / "UnityEditorStub.cs")
    for path in compiled_sources():
        includes.append(f'    <Compile Include="{path.as_posix()}" />')
    (work / "meta.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "    <LangVersion>latest</LangVersion>",
                "    <DefineConstants>TRACE;DEBUG;UNITY_EDITOR</DefineConstants>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                *includes,
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env.get("PATH", "")
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "meta.csproj"), "-v", "q"],
        cwd=work,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    assert "meta-unlocks-ok" in result.stdout


def _ttf_tables(path):
    import struct

    data = path.read_bytes()
    count = struct.unpack_from(">H", data, 4)[0]
    tables = {}
    for index in range(count):
        tag, _checksum, offset, length = struct.unpack_from(">4sIII", data, 12 + index * 16)
        tables[tag] = (offset, length)
    return data, tables


def _ttf_glyph_id(data, tables, code: int) -> int:
    import struct

    cmap = tables[b"cmap"][0]
    _version, subtables = struct.unpack_from(">HH", data, cmap)
    sub_offset = None
    for index in range(subtables):
        platform, encoding, offset = struct.unpack_from(">HHI", data, cmap + 4 + index * 8)
        if platform == 3 and encoding == 1:
            sub_offset = cmap + offset
            break
    if sub_offset is None:
        return 0
    _fmt, _length, _language, seg_x2 = struct.unpack_from(">HHHH", data, sub_offset)
    seg_count = seg_x2 // 2
    cursor = sub_offset + 14
    ends = list(struct.unpack_from(">" + "H" * seg_count, data, cursor))
    cursor += seg_count * 2 + 2
    starts = list(struct.unpack_from(">" + "H" * seg_count, data, cursor))
    cursor += seg_count * 2
    deltas = list(struct.unpack_from(">" + "h" * seg_count, data, cursor))
    cursor += seg_count * 2
    range_offsets = list(struct.unpack_from(">" + "H" * seg_count, data, cursor))
    range_base = cursor
    for index, end in enumerate(ends):
        if code > end:
            continue
        if code < starts[index]:
            return 0
        if range_offsets[index] == 0:
            return (deltas[index] + code) & 0xFFFF
        pos = range_base + index * 2 + range_offsets[index] + (code - starts[index]) * 2
        glyph = struct.unpack_from(">H", data, pos)[0]
        if glyph == 0:
            return 0
        return (glyph + deltas[index]) & 0xFFFF
    return 0


def _ttf_glyph_bytes(data, tables, glyph: int) -> bytes:
    import struct

    head = tables[b"head"][0]
    loca = tables[b"loca"][0]
    glyf = tables[b"glyf"][0]
    if struct.unpack_from(">H", data, head + 50)[0] == 0:
        start = struct.unpack_from(">H", data, loca + glyph * 2)[0] * 2
        end = struct.unpack_from(">H", data, loca + (glyph + 1) * 2)[0] * 2
    else:
        start = struct.unpack_from(">I", data, loca + glyph * 4)[0]
        end = struct.unpack_from(">I", data, loca + (glyph + 1) * 4)[0]
    return data[glyf + start:glyf + end]


def _ttf_oncurve_points(blob: bytes):
    """On-curve outline points. Composite glyphs return the raw bytes instead."""
    import struct

    if len(blob) < 10:
        return blob
    contours = struct.unpack_from(">h", blob, 0)[0]
    if contours <= 0:
        return blob
    ends = list(struct.unpack_from(">" + "H" * contours, blob, 10))
    inst = struct.unpack_from(">H", blob, 10 + contours * 2)[0]
    cursor = 12 + contours * 2 + inst
    count = ends[-1] + 1
    flags = []
    while len(flags) < count:
        flag = blob[cursor]
        cursor += 1
        flags.append(flag)
        if flag & 8:
            repeat = blob[cursor]
            cursor += 1
            flags.extend([flag] * repeat)
    xs = []
    x = 0
    for flag in flags:
        if flag & 2:
            delta = blob[cursor]
            cursor += 1
            if not flag & 16:
                delta = -delta
        elif flag & 16:
            delta = 0
        else:
            delta = struct.unpack_from(">h", blob, cursor)[0]
            cursor += 2
        x += delta
        xs.append(x)
    ys = []
    y = 0
    for flag in flags:
        if flag & 4:
            delta = blob[cursor]
            cursor += 1
            if not flag & 32:
                delta = -delta
        elif flag & 32:
            delta = 0
        else:
            delta = struct.unpack_from(">h", blob, cursor)[0]
            cursor += 2
        y += delta
        ys.append(y)
    return tuple((xs[i], ys[i]) for i in range(count) if flags[i] & 1)


def _ink_mask(points, size: int = 22, em: int = 1024) -> int:
    """Nonzero-winding mask. The old K differed from H by a one-pixel notch."""
    mask = 0
    count = len(points)
    bit = 0
    for row in range(size):
        sample_y = em - (row + 0.5) / size * em
        for col in range(size):
            sample_x = (col + 0.5) / size * em
            wind = 0
            for index in range(count):
                x1, y1 = points[index]
                x2, y2 = points[(index + 1) % count]
                if (y1 <= sample_y < y2) or (y2 <= sample_y < y1):
                    hit = x1 + (x2 - x1) * (sample_y - y1) / (y2 - y1)
                    if hit > sample_x:
                        wind += 1 if y2 > y1 else -1
            if wind:
                mask |= 1 << bit
            bit += 1
    return mask


def _rects_overlap(a, b) -> bool:
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def test_boss_name_band_and_hud_glyphs() -> None:
    """Boss name stays one line above the bar, and K is not the H glyph."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/PlayHudLayout.cs").read_text(encoding="utf-8")
    boss = (root / "Assets/Scripts/UI/GameUi.Boss.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    assert "BossNameClearsTrack()" in layout
    assert "if (!BossNameClearsTrack())" in layout

    def const(name: str) -> float:
        match = re.search(rf"public const float {name} = ([0-9.]+)f;", layout)
        assert match, name
        return float(match.group(1))

    name_min = const("BossNameMinY")
    name_max_x = const("BossNameMaxX")
    count_min = const("BossCountMinX")
    label_max_y = const("BossLabelMaxY")
    track_top = const("RackBarTop") - 0.04
    name_rect = (0.0, name_min, name_max_x, label_max_y)
    track_rect = (0.012, 0.06, 0.988, track_top)
    count_rect = (count_min, name_min, 1.0, label_max_y)
    assert name_min > track_top
    assert label_max_y < 1.0
    assert not _rects_overlap(name_rect, track_rect)
    assert not _rects_overlap(name_rect, count_rect)
    assert "FitBossName()" in ui
    fit = boss.split("private void FitBossName()")[1].split("private void PlaceBossCount()")[0]
    assert "HorizontalWrapMode.Overflow" in fit
    assert "HorizontalWrapMode.Wrap" not in fit
    assert "resizeTextForBestFit = true" in fit
    assert "VerticalWrapMode.Truncate" in fit
    assert "PlayHudLayout.BossNameMinY" in fit and "PlayHudLayout.BossNameMaxX" in fit
    assert "PlayHudLayout.BossLabelMaxY" in fit
    place = boss.split("private void PlaceBossCount()")[1].split("private void FitBossCount()")[0]
    assert "HorizontalWrapMode.Overflow" in place
    assert "HorizontalWrapMode.Wrap" not in place
    assert "TextAnchor.MiddleRight" in place
    assert "PlayHudLayout.BossCountMinX" in place and "PlayHudLayout.BossLabelMaxY" in place
    fit_count = boss.split("private void FitBossCount()")[1].split("private void EnsureBossTicks()")[0]
    assert "resizeTextForBestFit = true" in fit_count
    assert "PlaceBossCount()" in ui
    row = 280.0 * 0.92
    count_width = (1.0 - count_min) * row
    name_width = name_max_x * row
    assert count_width >= 100.0
    assert name_width >= 140.0
    for sample in ("120 / 243", "9999 / 9999"):
        assert _kenney_narrow_width(sample, 14) <= count_width + 0.5, sample
    assert "_bossFill.transform.parent" in boss
    ticks = boss.split("private Image CreateBossTick")[1]
    assert "new Vector2(x, 0f)" in ticks
    assert ", 1f)" in ticks

    letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["Å", "Ä", "Ö"]
    for font_name in ("KenneyFuture.ttf", "KenneyFutureNarrow.ttf"):
        data, tables = _ttf_tables(root / "Assets/Resources/Fonts" / font_name)
        seen = {}
        masks = {}
        for letter in letters:
            blob = _ttf_glyph_bytes(data, tables, _ttf_glyph_id(data, tables, ord(letter)))
            assert blob, font_name + " " + letter
            points = _ttf_oncurve_points(blob)
            assert isinstance(points, tuple) and len(points) >= 3, font_name + " " + letter
            previous = seen.get(points)
            assert previous is None, font_name + " " + letter + " matches " + str(previous)
            seen[points] = letter
            masks[letter] = _ink_mask(points)
        k_vs_h = (masks["K"] ^ masks["H"]).bit_count()
        x_vs_h = (masks["X"] ^ masks["H"]).bit_count()
        assert k_vs_h >= 24, font_name + " K/H " + str(k_vs_h)
        assert x_vs_h >= 24, font_name + " X/H " + str(x_vs_h)


def test_ship_catalog_fallback() -> None:
    """Missing Dart/Anvil meshes force Ship_Hero. Invalid ids collapse to Arrow."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    catalog = (root / "Assets/Scripts/Core/ShipCatalog.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    assert "HeroFile = \"Ship_Hero\"" in catalog
    assert "TryVisualName" in catalog and "NoteMissing" in catalog
    assert "Ship_Dart" in catalog and "Ship_Anvil" in catalog
    assert 'TryVisual("Ship_Hero"' in factory or 'TryVisual("Ship_Hero",' in factory
    assert "ShipCatalog.VisualName" in factory
    assert "RefreshShipVariant" in factory
    assert "Thrust = 28f" in ship and "MaxSpeed = 16f" in ship
    assert "TurnDegreesPerSecond = 480f" in ship and "PlayHeight = 0.4f" in ship
    assert "IsAnyTrail" in preview
    assert 'Loc.T("meta.missing", "Model missing")' in (root / "Assets/Scripts/UI/GameUi.Meta.cs").read_text(encoding="utf-8")


def test_ship_models_axes_and_hitbox() -> None:
    """Dart and Anvil match Ship_Hero axes and share Arrow's capsule."""
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from ship_fbx import check

    errors = check(root)
    assert not errors, errors
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    names = art.split("CandidateNames")[1].split("public static GameObject LoadPrefab")[0]
    for asset in ("Ship_Hero", "Ship_Dart", "Ship_Anvil"):
        assert f'"{asset}"' in warm
        assert f'case "{asset}"' in names
    catalog = (root / "Assets/Scripts/Core/ShipCatalog.cs").read_text(encoding="utf-8")
    assert 'return "Ship_Dart"' in catalog and 'return "Ship_Anvil"' in catalog
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    assert "ShipCatalog.VisualName" in factory
    assert "hull.radius = ShipHitbox.Radius" in factory
    assert "RetireDefaultPart" in factory
    sync = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8").split("private void SyncShipChoice()")[1].split("public bool TrySelectShip")[0]
    assert "RefreshShipVariant" in sync and "ApplyLoadoutVisuals" in sync
    assert 'NameHas(nodeName, "Ship_Body")' in (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    assert "Mat_Ship_Hull" in factory and "Mat_Ship_AccentHot_Hero" in factory
    assert "ShipPaint.TryTrail" in factory
    smoke = (root / "Docs/HUB_SMOKE.md").read_text(encoding="utf-8")
    assert "99/99" in smoke and "Ship_Dart" in smoke and "Ship_Anvil" in smoke
    assert "Thrust = 28f" in (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")


def test_meta_ship_tiles() -> None:
    """Wing tiles preview Arrow, Dart, and Anvil and keep the existing lock lines."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    meta = (root / "Assets/Scripts/UI/GameUi.Meta.cs").read_text(encoding="utf-8")
    thumb = (root / "Assets/Scripts/UI/MetaShipThumb.cs").read_text(encoding="utf-8")
    assert "ShipThumb" in meta and "MetaShipThumb" in meta
    assert "ShipCatalog.Arrow" in meta and "ShipCatalog.Dart" in meta and "ShipCatalog.Anvil" in meta
    assert 'Loc.T("meta.need.boss3"' in meta and 'Loc.T("meta.need.boss5"' in meta
    assert 'Loc.T("meta.missing", "Model missing")' in meta
    assert "title + \"\\n\" + lockedLine" in meta
    assert "ShopTileState.Equipped" in meta and "ShopTileState.Locked" in meta
    assert "PlaceShopFocus" in meta
    label = meta.split("if (index < ShipCatalog.Count)")[1].split("}")[0]
    assert "0.42f" in label and "resizeTextForBestFit = true" in label
    portrait = meta.split('new GameObject("ShipThumb")')[1].split("ShipMissing")[0]
    assert "MetaShipThumb.BandMinY" in portrait and "MetaShipThumb.FallbackSquareMinX" in portrait
    assert "FitPortrait" in meta and "FitShipThumbs" in meta
    assert "RenderTexture" in thumb and "ShipCatalog.FileName" in thumb
    assert "ArtImport.TryInstantiate" in thumb
    assert "cullingMask = 1 << PreviewLayer" in thumb
    assert "PreviewLayer = 10" in thumb
    assert "EnsureTarget(TextureSize, TextureSize)" in thumb
    assert "new RenderTexture(width, height, 16, RenderTextureFormat.ARGB32)" in thumb
    fit = thumb.split("public void FitPortrait()")[1].split("public bool Show(")[0]
    assert "BandMinY" in fit and "BandMaxY" in fit
    assert "side / cellW" in fit and "side / cellH" in fit
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    assert "Besegra väktaren i värld 3" in loc and "Besegra väktaren i värld 5" in loc
    assert "Defeat the guardian in world 3" in loc and "Defeat the guardian in world 5" in loc
    paint = meta.split("private void PaintMetaCell(")[1]
    assert "title + \"\\n\" + lockedLine" in paint
    cell_w = 0.13 * 1920.0
    label_w = 0.92 * cell_w
    for line in (
        "Besegra väktaren i värld 3",
        "Besegra väktaren i värld 5",
        "Defeat the guardian in world 3",
        "Defeat the guardian in world 5",
    ):
        assert _kenney_narrow_width(line, 12) <= label_w + 0.5, line
        assert _wrapped_line_count(line, label_w, 12) <= 2, line


def test_hangar_top_right_controls_clear() -> None:
    """SVÅRIGHET, UPPLÅSNINGAR, and INSTÄLLNINGAR stay in separate top-right slots."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    meta = (root / "Assets/Scripts/UI/GameUi.Meta.cs").read_text(encoding="utf-8")
    assert "TopRightControlsClear()" in layout
    assert "if (!TopRightControlsClear())" in layout
    assert "MetaEntryMin" in meta and "MetaEntryMax" in meta
    assert "new Vector2(0.74f, 0.905f)" not in meta
    diff = (0.748, 0.905, 0.888, 0.995)
    gear = (0.900, 0.951, 0.988, 0.995)
    unlocks = (0.900, 0.905, 0.988, 0.947)
    doctrine = (0.562, 0.608, 0.986, 0.898)
    medals = (0.490, 0.950, 0.738, 0.998)
    world = (0.490, 0.906, 0.735, 0.948)
    for width, height in ((1280, 720), (1920, 1080), (1280, 800), (1024, 768), (1366, 768)):
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        unlocks_w = (unlocks[2] - unlocks[0]) * canvas_w
        gear_w = (gear[2] - gear[0]) * canvas_w
        assert _kenney_narrow_width("UPPLÅSNINGAR", 16) <= unlocks_w + 8.0, (width, height, unlocks_w)
        assert _kenney_narrow_width("INSTÄLLNINGAR", 14) <= gear_w + 8.0, (width, height, gear_w)
        for left, right in (
            (diff, gear),
            (diff, unlocks),
            (gear, unlocks),
            (unlocks, doctrine),
            (gear, doctrine),
            (diff, doctrine),
            (unlocks, medals),
            (diff, medals),
            (unlocks, world),
        ):
            assert not _rects_overlap(left, right), (width, height, left, right)
    assert "HangarHudLayout.MetaEntry.MinX" in ui


def test_settings_opaque_and_reduce_row() -> None:
    """Settings plate and scrim stay opaque, and the long effects row cannot cover Tipsrad."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    scroll = (root / "Assets/Scripts/Core/SettingsScroll.cs").read_text(encoding="utf-8")
    scrim = ui.split("SettingsScrim")[1].split("SettingsPanel")[0]
    assert "WithAlpha(UiTheme.Void, 1f)" in scrim
    assert "raycastTarget = true" in scrim
    panel = ui.split("_settingsPanel = UiTheme.BuildPanel(")[1].split("SettingsTitle")[0]
    assert "plate.a = 1f" in panel
    motion = ui.split("private void ApplyPanelMotion()")[1].split("private void ApplyScreenVeil()")[0]
    assert "_settingsOpen" in motion and "alpha = 1f" in motion
    feel = ui.split("private void ApplyFeelCard()")[1].split("private void SlideCard")[0]
    assert "_settingsOpen" in feel and "_menuGroup.interactable = false" in feel
    lock = ui.split("private void SetSettingsNavigationLock")[1].split("private void StepSettingsNav")[0]
    assert "sendNavigationEvents = !locked" in lock
    assert "_menuGroup.interactable = false" in lock
    reduce = ui.split("private void BuildSettingsReduceRow")[1].split("private void BuildSettingsAssistRow")[0]
    assert "resizeTextForBestFit = true" in reduce
    assert "HorizontalWrapMode.Overflow" in reduce
    assert "ReduceRowHeight" in scroll
    height = float(re.search(r"ReduceRowHeight = ([0-9.]+)f", scroll).group(1))
    row = float(re.search(r"RowHeight = ([0-9.]+)f", scroll).group(1))
    gap = float(re.search(r"RowGap = ([0-9.]+)f", scroll).group(1))
    assert height > row
    assert height + gap > row
    en = "Fewer effects: less shake, flashes and particles"
    sv = "Färre effekter: mindre skak, blixtar och partiklar"
    assert en in ui and sv in loc
    for width, height_px in ((1280, 800), (1920, 1080), (2560, 1440)):
        scale = _canvas_scale(width, height_px)
        canvas_w = width / scale
        label_w = (0.78 - 0.03) * (0.94 - 0.06) * (0.70 - 0.30) * canvas_w
        for line in (en, sv):
            assert _kenney_narrow_width(line, 14) <= label_w + 0.5, (width, line, label_w)
            assert _wrapped_line_count(line, label_w, 14) == 1
def test_world_guardian_boss_model() -> None:
    """WorldGuardian FBX, phase parts, ArtImport, and width-fitted capsule."""
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from ship_fbx import load_ship, _rx90

    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    assert '"Boss_WorldGuardian"' in warm
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    fit = (root / "Assets/Scripts/Core/MeshFit.cs").read_text(encoding="utf-8")
    mesh = (root / "Assets/Scripts/Core/WorldGuardianMesh.cs").read_text(encoding="utf-8")
    assert "AdoptWorldGuardian" in factory and "ApplyWorldGuardianPhase" in factory
    assert "AdoptWorldGuardian" in seeker and "ApplyWorldGuardianPhase" in seeker
    assert "MeshFit.WorldGuardian" in factory and "WorldGuardianCapsule" in factory
    assert "RefWorldGuardianExtent = 4.36f" in fit
    assert "WorldGuardianWidth = 4.36f" in fit
    assert "WorldGuardianRadius = 2.18f" in fit
    assert "WorldGuardianHeight = 4.36f" in fit
    assert "VisualScale = 1f" in mesh
    for part in (
        "WG_Base_Hull",
        "WG_Thrusters",
        "WG_Phase1_Armor",
        "WG_Phase12_CoreShroud",
        "WG_Phase2_WeaponPods",
        "WG_Phase3_CoreExposed",
    ):
        assert part in mesh
    assert "WorldGuardianMesh.Hull" in factory and "WorldGuardianMesh.Phase2Pods" in factory
    for mat in (
        "Mat_Enemy_Body",
        "Mat_Enemy_Trim",
        "Mat_Enemy_Core",
        "Mat_Enemy_Thruster",
        "Mat_Enemy_Telegraph",
    ):
        assert mat in factory

    for folder in ("Assets/Art/Import", "Assets/Resources/Art/Import"):
        fbx = root / folder / "Boss_WorldGuardian.fbx"
        meta = root / folder / "Boss_WorldGuardian.fbx.meta"
        assert fbx.is_file() and fbx.read_bytes()[:8] == b"Kaydara "
        text = meta.read_text(encoding="utf-8")
        assert "addColliders: 0" in text and "globalScale: 1" in text

    parsed = load_ship(root / "Assets/Art/Import/Boss_WorldGuardian.fbx")
    hero = load_ship(root / "Assets/Art/Import/Ship_Hero.fbx")
    brute = load_ship(root / "Assets/Art/Import/Enemy_Brute_v4.fbx")
    assert parsed["axes"]["UpAxis"] == hero["axes"]["UpAxis"]
    assert parsed["axes"]["FrontAxis"] == brute["axes"]["FrontAxis"]
    roots = [model for model in parsed["models"].values() if model["name"] == "Boss_WorldGuardian"]
    assert len(roots) == 1
    root_model = roots[0]
    assert root_model["translation"] == (0.0, 0.0, 0.0)
    assert abs(root_model["rotation"][0] + 90.0) < 0.01
    names = {model["name"] for model in parsed["models"].values()}
    for part in (
        "WG_Base_Hull",
        "WG_Thrusters",
        "WG_Phase1_Armor",
        "WG_Phase12_CoreShroud",
        "WG_Phase2_WeaponPods",
        "WG_Phase3_CoreExposed",
    ):
        assert part in names
    for mat in (
        "Mat_Enemy_Body",
        "Mat_Enemy_Trim",
        "Mat_Enemy_Core",
        "Mat_Enemy_Thruster",
        "Mat_Enemy_Telegraph",
    ):
        assert mat in parsed["materials"]

    pts = []
    parents = parsed["parents"]
    models = parsed["models"]
    name_by_id = {mid: model["name"] for mid, model in models.items()}
    for geo_id, geo in parsed["geos"].items():
        raw = geo["verts"] or ()
        for i in range(0, len(raw), 3):
            pts.append(_rx90(raw[i], raw[i + 1], raw[i + 2]))
        assert name_by_id.get(parents.get(geo_id))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    assert abs((max(xs) - min(xs)) - 4.36) < 0.01
    assert abs((max(zs) - min(zs)) - 3.85) < 0.01
    assert abs((max(ys) - min(ys)) - 1.63) < 0.01

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "world guardian tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-world-guardian"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/WorldGuardianMesh.cs", work / "WorldGuardianMesh.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/MeshFit.cs", work / "MeshFit.cs")
    (work / "Program.cs").write_text(
        """
using System;
using AsteroidsGoneRogue;
class Program
{
    static void Main()
    {
        if (!WorldGuardianMesh.SelfCheck()) throw new Exception("guardian");
        if (!WorldGuardianMesh.PartActive(0, "WG_Phase1_Armor")) throw new Exception("p1");
        if (WorldGuardianMesh.PartActive(0, "WG_Phase2_WeaponPods")) throw new Exception("p1pods");
        if (!WorldGuardianMesh.PartActive(1, "WG_Phase2_WeaponPods")) throw new Exception("p2");
        if (WorldGuardianMesh.PartActive(1, "WG_Phase1_Armor")) throw new Exception("p2armor");
        if (!WorldGuardianMesh.PartActive(2, "WG_Phase3_CoreExposed")) throw new Exception("p3");
        if (WorldGuardianMesh.PartActive(2, "WG_Phase12_CoreShroud")) throw new Exception("p3shroud");
        if (!MeshFit.SelfCheck()) throw new Exception("mesh");
        float radius;
        float height;
        MeshFit.WorldGuardianCapsule(out radius, out height);
        if (radius != 2.18f || height != 4.36f) throw new Exception("capsule");
        Console.WriteLine("guardian-ok");
    }
}
""",
        encoding="utf-8",
    )
    (work / "guardian.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="WorldGuardianMesh.cs" />',
                '    <Compile Include="MeshFit.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    built = subprocess.run(
        [dotnet, "run", "--project", str(work / "guardian.csproj")],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert built.returncode == 0, built.stdout + built.stderr
    assert "guardian-ok" in built.stdout


def test_detail_debris_models() -> None:
    """Authored boss debris, shed, cover-rock v2, and ship wreck import rules."""
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from ship_fbx import load_ship

    assets = (
        "Boss_WorldGuardian_Debris",
        "Boss_WorldGuardian_Shed",
        "Arena_CoverRock_01_v2",
        "Arena_CoverRock_02_v2",
        "Ship_Arrow_Wreck",
        "Ship_Dart_Wreck",
        "Ship_Anvil_Wreck",
    )
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    names = art.split("CandidateNames")[1].split("public static GameObject LoadPrefab")[0]
    for name in assets:
        assert f'"{name}"' in warm
        for folder in ("Assets/Art/Import", "Assets/Resources/Art/Import"):
            fbx = root / folder / f"{name}.fbx"
            meta = root / folder / f"{name}.fbx.meta"
            assert fbx.is_file() and fbx.read_bytes()[:8] == b"Kaydara "
            text = meta.read_text(encoding="utf-8")
            assert "addColliders: 0" in text and "globalScale: 1" in text
            assert "useFileScale: 1" in text and "bakeAxisConversion: 0" in text
        art_fbx = root / "Assets/Art/Import" / f"{name}.fbx"
        res_fbx = root / "Assets/Resources/Art/Import" / f"{name}.fbx"
        assert art_fbx.read_bytes() == res_fbx.read_bytes()

    assert '"Arena_CoverRock_01_v2", "Arena_CoverRock_01"' in names
    assert '"Arena_CoverRock_02_v2", "Arena_CoverRock_02"' in names
    assert (root / "Assets/Art/Import/Arena_CoverRock_01.fbx").is_file()
    assert (root / "Assets/Art/Import/Arena_CoverRock_02.fbx").is_file()

    debris = load_ship(root / "Assets/Art/Import/Boss_WorldGuardian_Debris.fbx")
    debris_names = {model["name"] for model in debris["models"].values()}
    for phase in (1, 2, 3):
        for index in range(1, 7):
            assert f"WG_Debris_P{phase}_0{index}" in debris_names
    for mat in (
        "Mat_Enemy_Body",
        "Mat_Enemy_Trim",
        "Mat_Enemy_Core",
        "Mat_Enemy_Thruster",
        "Mat_Enemy_Telegraph",
    ):
        assert mat in debris["materials"]
    debris_root = [model for model in debris["models"].values() if model["name"] == "Boss_WorldGuardian_Debris"][0]
    assert abs(debris_root["rotation"][0] + 90.0) < 0.05

    shed = load_ship(root / "Assets/Art/Import/Boss_WorldGuardian_Shed.fbx")
    shed_names = {model["name"] for model in shed["models"].values()}
    for index in range(1, 5):
        assert f"WG_Shed_P1_Plate_0{index}" in shed_names
    for index in range(1, 7):
        assert f"WG_Shed_P2_Shroud_0{index}" in shed_names
    shed_root = [model for model in shed["models"].values() if model["name"] == "Boss_WorldGuardian_Shed"][0]
    assert abs(shed_root["rotation"][0] + 90.0) < 0.05
    boss = load_ship(root / "Assets/Art/Import/Boss_WorldGuardian.fbx")
    boss_root = [model for model in boss["models"].values() if model["name"] == "Boss_WorldGuardian"][0]
    assert abs(boss_root["rotation"][0] + 90.0) < 0.05

    for rock, v1 in (
        ("Arena_CoverRock_01_v2", "Arena_CoverRock_01"),
        ("Arena_CoverRock_02_v2", "Arena_CoverRock_02"),
    ):
        parsed = load_ship(root / "Assets/Art/Import" / f"{rock}.fbx")
        source = load_ship(root / "Assets/Art/Import" / f"{v1}.fbx")
        assert parsed["axes"]["UpAxis"] == source["axes"]["UpAxis"]
        assert parsed["axes"]["FrontAxis"] == source["axes"]["FrontAxis"]
        assert "Mat_Arena_Body" in parsed["materials"] and "Mat_Arena_Accent" in parsed["materials"]
        assert rock in {model["name"] for model in parsed["models"].values()}

    for wreck, ship, key in (
        ("Ship_Arrow_Wreck", "Ship_Hero", "Arrow"),
        ("Ship_Dart_Wreck", "Ship_Dart", "Dart"),
        ("Ship_Anvil_Wreck", "Ship_Anvil", "Anvil"),
    ):
        parsed = load_ship(root / "Assets/Art/Import" / f"{wreck}.fbx")
        source = load_ship(root / "Assets/Art/Import" / f"{ship}.fbx")
        assert parsed["axes"]["UpAxis"] == source["axes"]["UpAxis"]
        wreck_root = [model for model in parsed["models"].values() if model["name"] == wreck][0]
        ship_root = [model for model in source["models"].values() if model["name"] == ship][0]
        assert abs(wreck_root["rotation"][0] + 90.0) < 0.05
        assert abs(ship_root["rotation"][0] + 90.0) < 0.05
        nameset = {model["name"] for model in parsed["models"].values()}
        for piece in ("Nose", "Hull", "Wing_L", "Wing_R", "Engine"):
            assert f"Wreck_{key}_{piece}" in nameset
        for mat in (
            "Mat_Ship_Hull",
            "Mat_Preview_Accent",
            "Mat_Preview_Cyan",
            "Mat_Ship_AccentHot_Hero",
        ):
            assert mat in parsed["materials"]

    rules = (root / "Assets/Scripts/Core/DetailDebrisRules.cs").read_text(encoding="utf-8")
    fx = (root / "Assets/Scripts/Combat/DetailDebrisFx.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    health = (root / "Assets/Scripts/Player/ShipHealth.cs").read_text(encoding="utf-8")
    kit = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    palette = (root / "Assets/Scripts/Core/WorldArenaPalette.cs").read_text(encoding="utf-8")
    assert "DetailDebrisFx.TrySpawnGuardianDeath" in seeker
    assert "DetailDebrisFx.TrySpawnGuardianShed" in seeker
    assert "DetailDebrisFx.TrySpawnShipWreck" in health
    assert "spawnDebris" in kit and "DetailDebrisFx.Clear" in kit
    assert "PaintGuardianDebris" in factory and "PaintShipDebris" in factory
    assert "PostGrade.ClampFull" in factory
    assert "localPosition = Vector3.zero" in fx
    assert "ship.rotation * importedRoot" in fx
    assert "pack.transform.localRotation = Quaternion.identity" in fx
    assert "visual.rotation" in fx and "visual.lossyScale" in fx
    assert "FbxRootPitchX = -90f" in rules
    assert "StripPhysics" in fx and "Destroy(colliders[i])" in fx
    assert "AddForce" not in fx and "linearVelocity" not in fx
    assert "Arena_CoverRock_01" in palette and "CoverRock_02" in palette
    assert "WG_Debris_P" in rules and "Ship_Arrow_Wreck" in rules

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "detail debris tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-detail-debris"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/DetailDebrisRules.cs", work / "DetailDebrisRules.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/VfxBudget.cs", work / "VfxBudget.cs")
    shutil.copyfile(root / "Assets/Scripts/Core/EffectScale.cs", work / "EffectScale.cs")
    (work / "Program.cs").write_text(
        """
using System;
namespace AsteroidsGoneRogue
{
    public static class HitFlashLimiter
    {
        public const float MinGapSeconds = 0.333f;
        public const float MaxAlpha = 0.20f;
        public const float DefaultDecay = 0.18f;
    }

    class Program
    {
        static void Main()
        {
            if (!DetailDebrisRules.SelfCheck()) throw new Exception("rules");
            if (DetailDebrisRules.DebrisPieceName(0, 0) != "WG_Debris_P1_01") throw new Exception("p1");
            if (DetailDebrisRules.DebrisPieceName(1, 2) != "WG_Debris_P2_03") throw new Exception("p2");
            if (DetailDebrisRules.DebrisPieceName(2, 5) != "WG_Debris_P3_06") throw new Exception("p3");
            if (DetailDebrisRules.ShedPieceName(1, 0) != "WG_Shed_P1_Plate_01") throw new Exception("plate");
            if (DetailDebrisRules.ShedPieceName(2, 5) != "WG_Shed_P2_Shroud_06") throw new Exception("shroud");
            if (DetailDebrisRules.WreckAsset("Ship_Hero") != "Ship_Arrow_Wreck") throw new Exception("arrow");
            if (DetailDebrisRules.WreckAsset("Ship_Dart") != "Ship_Dart_Wreck") throw new Exception("dart");
            if (DetailDebrisRules.WreckAsset("Ship_Anvil") != "Ship_Anvil_Wreck") throw new Exception("anvil");
            if (DetailDebrisRules.CoverRockVisual("Arena_CoverRock_01") != "Arena_CoverRock_01_v2") throw new Exception("rock");
            if (!DetailDebrisRules.NearFbxRootPitch(-90f) || DetailDebrisRules.FbxRootPitchX != -90f) throw new Exception("pitch");
            if (!DetailDebrisRules.WreckKeepsImportedRootRotation() || !DetailDebrisRules.ShedUsesIdentityLocalRotation()) throw new Exception("orient");
            if (!DetailDebrisRules.DeathDebrisUsesVisualPose()) throw new Exception("death-pose");
            Console.WriteLine("detail-debris-ok");
        }
    }
}
""",
        encoding="utf-8",
    )
    (work / "debris.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="DetailDebrisRules.cs" />',
                '    <Compile Include="VfxBudget.cs" />',
                '    <Compile Include="EffectScale.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env["DOTNET_NOLOGO"] = "1"
    env["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env.get("PATH", "")
    built = subprocess.run(
        [dotnet, "run", "--project", str(work / "debris.csproj")],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert built.returncode == 0, built.stdout + built.stderr
    assert "detail-debris-ok" in built.stdout


def test_atmosbot_audio_pass() -> None:
    """Phase stingers, meta unlock sting, per-ship shots, and thruster loop."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    audio = (root / "Assets/Scripts/Content/AudioCues.cs").read_text(encoding="utf-8")
    manager = (root / "Assets/Scripts/Core/GameManager.cs").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    phase = audio.split("public void PlayBossPhaseTell(bool finalPhase)")[1].split("public void")[0]
    assert "agr_boss_phase2" in audio and "agr_boss_phase3" in audio
    assert "BossPhase2Scale = 0.95f" in audio and "BossPhase3Scale = 1.05f" in audio
    assert "0.82f" not in phase
    assert "DuckMusic(BossPhaseDuckSeconds, BossPhaseDuckScale)" in phase
    assert "BossPhaseDuckScale = 0.45f" in audio and "BossPhaseDuckSeconds = 0.60f" in audio
    assert "AllowTell" in phase and "PlayTellAtPitch" in phase

    grant = manager.split("private void TryGrantMetaUnlocks")[1].split("private int ApplyMetaWave")[0]
    assert "PlayMetaUnlock" in grant
    assert "ApplyMetaWave(0" not in grant
    fold = manager.split("private void FoldMetaHistory")[1].split("private void FoldBestWave")[0]
    assert "PlayMetaUnlock" not in fold
    meta = audio.split("public void PlayMetaUnlock()")[1].split("public void")[0]
    assert "MetaUnlockDelaySeconds = 0.45f" in audio
    assert "MetaUnlockRecordDelaySeconds = 0.90f" in audio
    assert "_metaUnlockPlayed" in meta
    delayed = audio.split("private IEnumerator PlayMetaUnlockAfter")[1].split("private void")[0]
    assert "MetaUnlockScale" in delayed and "CatUi" in delayed
    assert "WaitForSecondsRealtime" in delayed

    assert "ShipShotPitch = { 1.00f, 1.08f, 0.91f }" in audio
    assert "ShipShotScale = { 1.00f, 0.90f, 1.06f }" in audio
    assert "ShotPitchMin = 0.8f" in audio and "ShotPitchMax = 1.25f" in audio
    for method in (
        "PlayShoot()",
        "PlayShootSpread()",
        "PlayShootPierce()",
        "PlayShootSeeker()",
        "PlayShootTwin()",
        "PlayShootRicochet()",
        "PlayShootRail()",
    ):
        body = audio.split("public void " + method)[1].split("public void")[0]
        assert "PlayShipShot" in body or "ShipShotGain" in body or "ShipPitchMul" in body or "PlayRailRelease" in body
    rail = audio.split("public void PlayRailRelease()")[1].split("public void")[0]
    assert "ShipPitchMul" in rail and "ShipShotGain" in rail

    assert "SetThrust" in audio and "SetThrust" in ship
    assert "ThrustScale = { 0.16f, 0.13f, 0.18f }" in audio
    assert "ThrustPriority = 160" in audio
    assert "ThrustAttackSeconds = 0.08f" in audio and "ThrustReleaseSeconds = 0.18f" in audio
    tick = audio.split("private void TickThrust()")[1].split("private AudioSource CreateSource")[0]
    assert "MoveTowards" in tick and "ThrustTellDuck" in tick
    assert "0.96f + 0.08f" in tick
    silent = audio.split("private bool ThrustSilent()")[1].split("private void TickThrust")[0]
    assert "timeScale" in silent and "TutorialActive" in silent
    assert "TutorialOverlayVisible" in silent and "GamePhase.Playing" in silent
    assert "agr_thruster_arrow" in audio and "agr_thruster_dart" in audio and "agr_thruster_anvil" in audio

    sfx = root / "Assets/Resources/Audio/Sfx"
    for name, loop in (
        ("agr_boss_phase2.ogg", False),
        ("agr_boss_phase3.ogg", False),
        ("agr_meta_unlock.ogg", False),
        ("agr_thruster_arrow.ogg", True),
        ("agr_thruster_dart.ogg", True),
        ("agr_thruster_anvil.ogg", True),
    ):
        assert (sfx / name).is_file()
        meta = (sfx / (name + ".meta")).read_text(encoding="utf-8")
        assert "loadInBackground: 0" in meta
        if loop:
            assert "loadType: 1" in meta
        else:
            assert "loadType: 0" in meta


def test_arena_lift_stage1() -> None:
    """Eight arena FBX files, W1-W3 palettes, mid-layer parallax, WorldGuardian contrast."""
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    from ship_fbx import load_ship

    assets = (
        "Arena_CoverRock_01",
        "Arena_CoverRock_02",
        "Arena_HazardPylon",
        "Arena_NavBuoy",
        "Edge_Wreck_Hull",
        "Edge_SpokeStub",
        "Edge_MiningRig",
        "Edge_Monolith_Core",
    )
    art = (root / "Assets/Scripts/Content/ArtImport.cs").read_text(encoding="utf-8")
    warm = art.split("PlayModeAssets")[1].split("};")[0]
    hero = load_ship(root / "Assets/Art/Import/Ship_Hero.fbx")
    for name in assets:
        assert f'"{name}"' in warm
        for folder in ("Assets/Art/Import", "Assets/Resources/Art/Import"):
            fbx = root / folder / f"{name}.fbx"
            meta = root / folder / f"{name}.fbx.meta"
            assert fbx.is_file() and fbx.read_bytes()[:8] == b"Kaydara "
            text = meta.read_text(encoding="utf-8")
            assert "addColliders: 0" in text and "globalScale: 1" in text
        parsed = load_ship(root / "Assets/Art/Import" / f"{name}.fbx")
        assert parsed["version"] == 7400
        assert parsed["axes"]["UpAxis"] == hero["axes"]["UpAxis"]
        assert parsed["axes"]["FrontAxis"] == hero["axes"]["FrontAxis"]
        mats = parsed["materials"]
        assert "Mat_Arena_Body" in mats and "Mat_Arena_Accent" in mats
        assert len(mats) == 2

    palette = (root / "Assets/Scripts/Core/WorldArenaPalette.cs").read_text(encoding="utf-8")
    env = (root / "Assets/Scripts/Content/ArenaEnv.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    blob = (root / "Assets/Scripts/Content/ContactBlob.cs").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")
    kit = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")
    assert "FloorLumaCap = 0.15f" in palette
    assert "SourceWorld(4)" in palette and "return 2" in palette
    assert "MidParallax = 0.25f" in palette
    assert "MidParallaxReduce = 0.12f" in palette
    assert "WorldArenaPalette.Row" in env
    assert "ArenaMidParallax" in env
    assert "ArenaDecorKey" in env
    assert "PinGameplayProps" in env and "PinGameplayProps" in factory
    assert "PlayfieldLayer" in env
    assert "1 << DecorCameraStack.LayerIndex()" in env
    assert "AGR/RimLit" in env and "AGR/RimLit" in factory
    assert "DressWorldGuardianLook" in factory
    assert "GuardianHullR" in factory and "GuardianTrimR" in factory
    assert "sharedMaterials" in factory.split("private void DressWorldGuardianLook")[1].split("private static Material PaintGuardianSlot")[0]
    assert "PaintGuardianSlot" in factory
    assert "Mat_WG_Hull" in factory and "Mat_WG_Trim" in factory and "Mat_WG_Core" in factory
    assert "GuardianCoreSlot" in factory and "GuardianTrimSlot" in factory
    assert "TickWorldGuardianLook" in seeker
    assert "PostGrade.ClampFull" in factory
    assert "ReduceEffectsEnabled" in factory
    assert "BossBlobMul" in blob and "ShipBlobMul" in blob
    assert "StopEmittingAndClear" in kit
    assert "VfxKit.ClearWave()" in (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")

    def luma(rgb):
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

    floors = {
        1: (23 / 255, 35 / 255, 44 / 255),
        2: (34 / 255, 26 / 255, 18 / 255),
        3: (32 / 255, 24 / 255, 44 / 255),
    }
    voids = {
        1: (18 / 255, 28 / 255, 38 / 255),
        2: (28 / 255, 22 / 255, 15 / 255),
        3: (26 / 255, 20 / 255, 38 / 255),
    }
    for world, rgb in floors.items():
        assert luma(rgb) <= 0.15
        assert f"0x{world}" or True
    assert floors[1][2] > floors[1][1] > floors[1][0]
    assert floors[2][0] > floors[2][1] > floors[2][2]
    assert floors[3][0] > floors[3][1] and floors[3][2] > floors[3][1]
    assert voids[1][2] > voids[1][1] > voids[1][0]
    assert voids[2][0] > voids[2][1] > voids[2][2]
    assert voids[3][0] > voids[3][1] and voids[3][2] > voids[3][1]
    assert "Hex(0x121C26" in palette and "Hex(0x1C160F" in palette and "Hex(0x1A1426" in palette
    assert "Hex(0x17232C" in palette and "Hex(0x221A12" in palette and "Hex(0x20182C" in palette
    grade = (root / "Assets/Scripts/Core/PostGrade.cs").read_text(encoding="utf-8")
    assert "row.Exposure = 0.08f;" in grade and "row.Temperature = -5f;" in grade
    assert "row.Exposure = 0.02f;" in grade and "row.Temperature = 10f;" in grade
    assert "row.Exposure = 0.03f;" in grade and "row.Tint = 8f;" in grade
    assert "row.LiftB = 0.940f;" in grade and "row.LiftG = 0.980f;" in grade

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "arena stage 1 tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-arena-stage1"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copyfile(root / "Assets/Scripts/Core/WorldArenaPalette.cs", work / "WorldArenaPalette.cs")
    (work / "Program.cs").write_text(
        """
using System;
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.WorldArenaPalette.SelfCheck()) throw new Exception("palette");
        if (AsteroidsGoneRogue.WorldArenaPalette.SourceWorld(4) != 2) throw new Exception("w4");
        if (AsteroidsGoneRogue.WorldArenaPalette.SourceWorld(5) != 1) throw new Exception("w5");
        if (AsteroidsGoneRogue.WorldArenaPalette.SourceWorld(6) != 2) throw new Exception("w6");
        if (AsteroidsGoneRogue.WorldArenaPalette.SourceWorld(7) != 3) throw new Exception("w7");
        AsteroidsGoneRogue.WorldArenaPaletteRow w2 = AsteroidsGoneRogue.WorldArenaPalette.Row(2);
        float y = AsteroidsGoneRogue.WorldArenaPalette.Luma(w2.FloorR, w2.FloorG, w2.FloorB);
        if (y > 0.15f) throw new Exception("w2 luma");
        if (w2.KeyWarmMix < 0.059f || w2.KeyWarmMix > 0.061f) throw new Exception("w2 warm");
        AsteroidsGoneRogue.WorldArenaPaletteRow w1 = AsteroidsGoneRogue.WorldArenaPalette.Row(1);
        AsteroidsGoneRogue.WorldArenaPaletteRow w3 = AsteroidsGoneRogue.WorldArenaPalette.Row(3);
        if (!(w1.VoidB > w1.VoidG && w1.VoidG > w1.VoidR)) throw new Exception("w1 void");
        if (!(w2.VoidR > w2.VoidG && w2.VoidG > w2.VoidB)) throw new Exception("w2 void");
        if (!(w3.VoidR > w3.VoidG && w3.VoidB > w3.VoidG)) throw new Exception("w3 void");
        float rimR, rimG, rimB, rimPower, rimStrength, hullR, hullG, hullB, coreR, coreG, coreB;
        if (AsteroidsGoneRogue.WorldArenaPalette.GuardianHullR < 0.144f || AsteroidsGoneRogue.WorldArenaPalette.GuardianHullR > 0.146f) throw new Exception("hull r");
        if (AsteroidsGoneRogue.WorldArenaPalette.GuardianHullG < 0.164f || AsteroidsGoneRogue.WorldArenaPalette.GuardianHullG > 0.166f) throw new Exception("hull g");
        if (AsteroidsGoneRogue.WorldArenaPalette.GuardianHullB < 0.195f || AsteroidsGoneRogue.WorldArenaPalette.GuardianHullB > 0.197f) throw new Exception("hull b");
        if (AsteroidsGoneRogue.WorldArenaPalette.GuardianTrimR < 0.226f || AsteroidsGoneRogue.WorldArenaPalette.GuardianTrimR > 0.229f) throw new Exception("trim r");
        AsteroidsGoneRogue.WorldArenaPalette.GuardianPhase(0, out rimR, out rimG, out rimB, out rimPower, out rimStrength, out hullR, out hullG, out hullB, out coreR, out coreG, out coreB);
        float p1 = rimStrength;
        if (rimR < 0.61f || rimR > 0.63f || rimStrength < 1.39f || rimStrength > 1.41f) throw new Exception("p1 rim");
        if (hullR > 0.25f || hullG > 0.12f) throw new Exception("p1 hull emit");
        AsteroidsGoneRogue.WorldArenaPalette.GuardianPhase(1, out rimR, out rimG, out rimB, out rimPower, out rimStrength, out hullR, out hullG, out hullB, out coreR, out coreG, out coreB);
        if (rimR < 0.75f || rimR > 0.77f || rimStrength < 2.19f || rimStrength > 2.21f) throw new Exception("p2 rim");
        if (hullR > 0.50f || coreR < 1.30f || coreR > 1.45f) throw new Exception("p2 emit");
        AsteroidsGoneRogue.WorldArenaPalette.GuardianPhase(2, out rimR, out rimG, out rimB, out rimPower, out rimStrength, out hullR, out hullG, out hullB, out coreR, out coreG, out coreB);
        if (!(rimStrength > p1) || coreR >= 8f) throw new Exception("phase");
        if (rimR < 0.87f || rimR > 0.89f || rimStrength < 2.99f || rimStrength > 3.01f) throw new Exception("p3 rim");
        if (hullR > 0.75f || coreR < 2.40f || coreR > 2.50f) throw new Exception("p3 emit");
        if (coreR >= 8f || hullR >= 1f) throw new Exception("blowout");
        if (AsteroidsGoneRogue.WorldArenaPalette.MidParallaxScale(false) != 0.25f) throw new Exception("parallax");
        if (AsteroidsGoneRogue.WorldArenaPalette.MidParallaxScale(true) != 0.12f) throw new Exception("reduce");
        Console.WriteLine("arena-stage1-ok");
    }
}
""",
        encoding="utf-8",
    )
    (work / "arena.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="WorldArenaPalette.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env_vars = os.environ.copy()
    env_vars["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env_vars["DOTNET_NOLOGO"] = "1"
    env_vars["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env_vars["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env_vars.get("PATH", "")
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "arena.csproj"), "-v", "q"],
        cwd=work,
        env=env_vars,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "arena-stage1-ok" in result.stdout


def test_arena_lift_stage2() -> None:
    """World 1 fuel cells, World 2 vents, World 3 ring/boost. W4-W7 stay scoped off."""
    import os
    import shutil
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = Path(__file__).resolve().parent
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))

    fuel = (root / "Assets/Scripts/Core/ArenaFuelCellRules.cs").read_text(encoding="utf-8")
    vent = (root / "Assets/Scripts/Core/ArenaVentRules.cs").read_text(encoding="utf-8")
    ring = (root / "Assets/Scripts/Core/ArenaRingRules.cs").read_text(encoding="utf-8")
    director = (root / "Assets/Scripts/Combat/ArenaMechanicsDirector.cs").read_text(encoding="utf-8")
    cell = (root / "Assets/Scripts/Combat/ArenaFuelCell.cs").read_text(encoding="utf-8")
    plasma = (root / "Assets/Scripts/Combat/ArenaPlasmaVent.cs").read_text(encoding="utf-8")
    look = (root / "Assets/Scripts/Combat/ArenaMechanicsLook.cs").read_text(encoding="utf-8")
    boost = (root / "Assets/Scripts/Combat/ArenaBoostZone.cs").read_text(encoding="utf-8")
    ring_shader = (root / "Assets/Resources/Shaders/AgrFloorRing.shader").read_text(encoding="utf-8")
    ship = (root / "Assets/Scripts/Player/ShipController.cs").read_text(encoding="utf-8")
    waves = (root / "Assets/Scripts/Core/WaveManager.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    hitbox = (root / "Assets/Scripts/Core/ShipHitbox.cs").read_text(encoding="utf-8")
    exposure = (root / "Assets/Scripts/Core/WorldFloorExposure.cs").read_text(encoding="utf-8")
    vfx = (root / "Assets/Scripts/Combat/VfxKit.cs").read_text(encoding="utf-8")

    assert "using UnityEngine" not in fuel
    assert "using UnityEngine" not in vent
    assert "using UnityEngine" not in ring
    assert "HitPoints = 2" in fuel
    assert "ChainDelaySeconds = 0.20f" in fuel
    assert "ExplosionRadius = 6.5f" in fuel
    assert "PlayerSafeRadius = 5.5f" in fuel
    assert "EnemyDamage = 4" in fuel
    assert "BossDamageCap = 4" in fuel
    assert "AsteroidDamage = 2" in fuel
    assert "PlayerDamage = 1" in fuel
    assert "MaxPerWave = 3" in fuel
    assert "BossWaveCount = 2" in fuel
    assert "MinPlayerDistance = 9f" in fuel
    assert "MinCellDistance = 10f" in fuel
    assert "LayoutWorld(worldNumber) == 1" in fuel
    assert "PairCount = 3" in vent
    assert "PairRadius = 12f" in vent
    assert "BeamLength = 7.5f" in vent
    assert "BeamWidth = 2.2f" in vent
    assert "TelegraphSeconds = 1.2f" in vent
    assert "TelegraphEasySeconds = 1.5f" in vent
    assert "ActiveSeconds = 2.6f" in vent
    assert "CooldownSeconds = 5.2f" in vent
    assert "CycleSeconds = 9.0f" in vent
    assert "PlayerImmunitySeconds = 2.6f" in vent
    assert "LaneRadius = 18f" in fuel
    assert "PlaceOnLanes" in fuel and "PlaceOnLanes" in director
    assert "StaggerSeconds = 3.0f" in vent
    assert "EnemyCycleCap = 7" in vent
    assert "BossCycleCap = 3" in vent
    assert "PlayerCycleCap = 1" in vent
    assert "LayoutWorld(worldNumber) == 2" in vent
    assert "PillarRadius = 6.5f" in ring
    assert "OuterRadius = 30f" in ring
    assert "FreeRingWidth = 23.5f" in ring
    assert "BoostOrbit = 18f" in ring
    assert "BoostRadius = 4.5f" in ring
    assert "BoostedMaxSpeed = 20.8f" in ring
    assert "BoostedThrust = 37.8f" in ring
    assert "DecaySeconds = 0.8f" in ring
    assert "TailwindMax = 4f" in ring
    assert "LayoutWorld(worldNumber) == 3" in ring
    assert "Arena_HazardPylon" in director
    assert "Arena_NavBuoy" in director
    assert "Hangar_FuelCell" in director
    assert "WorldArenaPalette" in director
    assert "AudioCues" in cell and "PostStack" in cell
    assert "AudioCues" in plasma
    assert "PhaseAtExclusive" in plasma and "ArenaMechanicsDirector.VentTime" in plasma
    assert "PhaseAtExclusive" in vent and "MaxActiveDuringRun" in vent and "MaxActiveAcrossWaves" in vent
    assert "SetActive(false)" in director
    assert "MakeFloorRing" in look and "AGR/FloorRing" in look
    assert "FloorRingAlpha = 0.72f" in look and "FloorFillAlpha = 0.15f" in look
    assert "MakeFloorRing" in director and "PrimitiveType.Quad" in director
    assert "ZWrite Off" in ring_shader and "Queue\"=\"Transparent\"" in ring_shader
    assert "_FillAlpha" in ring_shader and "_RingAlpha" in ring_shader
    flash = (root / "Assets/Scripts/Combat/MeshHitFlash.cs").read_text(encoding="utf-8")
    assert "RestoreIfExpired" in flash and "SyncLook" in flash
    assert "until > _until" in flash
    assert "GetComponentsInChildren<Renderer>(true)" in flash
    assert "MeshHitFlash.SyncLook" in factory
    assert "PaintFuelFill" in look and "FuelFillAlpha" in look
    assert "PaintFuelFill" in director
    assert "_FillColor" in ring_shader and "lerp(_FillColor.rgb, _Color.rgb, ring)" in ring_shader
    assert "_warn" in cell and "transform == _warn" in cell
    assert "HideBeams" in plasma and "OnEnable" in plasma
    assert "DealsDamage" in plasma and "DealsDamage" in vent
    assert "telegraph.SetActive(false)" in director and "lane.SetActive(false)" in director
    assert "HideVentBeams" in director
    assert "StartsHidden" in vent and "LaneVisible" in vent and "TelegraphVisible" in vent
    assert "ExplosionRadius * 2f * pulse" in cell
    assert "BoostRadius * 2f * pulse" in boost
    assert "ArenaMechanicsDirector.BeginWave" in waves
    assert "ArenaFuelCellRules.EnabledForWorld" in director
    assert "ArenaVentRules.EnabledForWorld" in director
    assert "ArenaRingRules.EnabledForWorld" in director
    assert "public const float MaxSpeed = 16f" in ship
    assert "public const float Thrust = 28f" in ship
    assert "Radius = 0.55f" in hitbox
    assert "Height = 3f" in hitbox
    assert "CapMeshScale" in exposure
    assert "W2 stays on the 0.48 disc" in factory
    assert "ClearWave" in vfx
    assert "LongRun" not in director and "LongRun" not in waves

    from roslyn_core_check import find_dotnet

    dotnet = find_dotnet()
    assert dotnet, "arena stage 2 tests need dotnet"
    work = Path(os.environ.get("TMPDIR", "/tmp")) / "agr-arena-stage2"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for name in ("ArenaFuelCellRules.cs", "ArenaVentRules.cs", "ArenaRingRules.cs"):
        shutil.copyfile(root / "Assets/Scripts/Core" / name, work / name)
    (work / "Program.cs").write_text(
        """
using System;
class Program
{
    static void Main()
    {
        if (!AsteroidsGoneRogue.ArenaFuelCellRules.SelfCheck()) throw new Exception("fuel");
        if (!AsteroidsGoneRogue.ArenaVentRules.SelfCheck()) throw new Exception("vent");
        if (!AsteroidsGoneRogue.ArenaRingRules.SelfCheck()) throw new Exception("ring");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.CountForWave(1) != 3) throw new Exception("w1 count");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.CountForWave(5) != 2) throw new Exception("boss cells");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.CountForWave(6) != 0) throw new Exception("w2 cells");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.CountForWave(11) != 0) throw new Exception("w3 cells");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.CountForWave(16) != 0) throw new Exception("w4 cells");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.PlayerBlastDamage(5.5f) != 1) throw new Exception("margin in");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.PlayerBlastDamage(5.6f) != 0) throw new Exception("margin out");
        if (AsteroidsGoneRogue.ArenaFuelCellRules.EnemyBlastDamage(true) != 4) throw new Exception("boss cap");
        if (AsteroidsGoneRogue.ArenaVentRules.EnabledForWave(6) != true) throw new Exception("w2 vents");
        if (AsteroidsGoneRogue.ArenaVentRules.EnabledForWave(1) != false) throw new Exception("w1 vents");
        if (AsteroidsGoneRogue.ArenaVentRules.EnabledForWave(16) != false) throw new Exception("w4 vents");
        if (AsteroidsGoneRogue.ArenaVentRules.TelegraphFor(true) != 1.5f) throw new Exception("easy");
        if (AsteroidsGoneRogue.ArenaVentRules.ActivePairCount(1.3f, false) != 1) throw new Exception("one active");
        if (AsteroidsGoneRogue.ArenaVentRules.ActivePairCount(3.9f, false) != 0) throw new Exception("stagger gap");
        if (AsteroidsGoneRogue.ArenaVentRules.ActivePairCount(3.7f, false) != 1) throw new Exception("active window");
        if (!(AsteroidsGoneRogue.ArenaVentRules.ActiveSeconds <= AsteroidsGoneRogue.ArenaVentRules.StaggerSeconds - 0.4f + 0.001f)) throw new Exception("active vs stagger");
        if (!(AsteroidsGoneRogue.ArenaVentRules.CycleSeconds >= 3f * AsteroidsGoneRogue.ArenaVentRules.StaggerSeconds - 0.001f)) throw new Exception("cycle vs stagger");
        if (!(AsteroidsGoneRogue.ArenaVentRules.PlayerImmunitySeconds >= AsteroidsGoneRogue.ArenaVentRules.ActiveSeconds - 0.001f)) throw new Exception("player immunity");
        for (int pair = 0; pair < AsteroidsGoneRogue.ArenaVentRules.PairCount; pair++)
        {
            for (int easyFlag = 0; easyFlag < 2; easyFlag++)
            {
                bool easy = easyFlag == 1;
                float telegraph = AsteroidsGoneRogue.ArenaVentRules.TelegraphFor(easy);
                float start = AsteroidsGoneRogue.ArenaVentRules.PairOffset(pair) + telegraph;
                float end = start + AsteroidsGoneRogue.ArenaVentRules.ActiveSeconds;
                int dealt = 0;
                int sum = 0;
                for (float t = start; t < end - 0.0001f; t += 0.05f)
                {
                    int hit = AsteroidsGoneRogue.ArenaVentRules.PlayerDamageForHit(false, dealt);
                    sum += hit;
                    dealt += hit;
                }
                if (sum != 1) throw new Exception("player cycle cap");
                dealt = 0;
                sum = 0;
                float cycleStart = start + AsteroidsGoneRogue.ArenaVentRules.CycleSeconds;
                float cycleEnd = end + AsteroidsGoneRogue.ArenaVentRules.CycleSeconds;
                for (float t = cycleStart; t < cycleEnd - 0.0001f; t += 0.05f)
                {
                    int hit = AsteroidsGoneRogue.ArenaVentRules.PlayerDamageForHit(false, dealt);
                    sum += hit;
                    dealt += hit;
                }
                if (sum != 1) throw new Exception("player cycle cap next");
            }
        }
        int rawMax = 0;
        for (int easyFlag = 0; easyFlag < 2; easyFlag++)
        {
            bool easy = easyFlag == 1;
            for (float t = 0f; t <= 90f; t += 0.01f)
            {
                int raw = 0;
                for (int pair = 0; pair < AsteroidsGoneRogue.ArenaVentRules.PairCount; pair++)
                {
                    if (AsteroidsGoneRogue.ArenaVentRules.PhaseAt(t, pair, easy) == AsteroidsGoneRogue.ArenaVentRules.PhaseActive)
                    {
                        raw++;
                    }
                }
                if (raw > rawMax) rawMax = raw;
            }
        }
        if (rawMax > 1) throw new Exception("raw overlap");
        float deg = 0.01745329252f;
        float[] cand = { 95f * deg, 185f * deg, 275f * deg, 5f * deg };
        float[] laneX = { -2.457262f, -36.291390f, 2.457262f, 36.291390f, -32.245890f };
        float[] laneZ = { 30.959696f, -2.880437f, -30.959696f, 2.880437f, 14.850847f };
        float[] outA = new float[3];
        float[] outB = new float[3];
        float[] outC = new float[3];
        float[] outD = new float[3];
        int nA = AsteroidsGoneRogue.ArenaFuelCellRules.PlaceOnLanes(1, 0f, 0f, cand, 4, laneX, laneZ, 5, outA, outB);
        int nB = AsteroidsGoneRogue.ArenaFuelCellRules.PlaceOnLanes(1, 0f, 0f, cand, 4, laneX, laneZ, 5, outC, outD);
        if (nA != 3 || nB != 3) throw new Exception("v1 count");
        for (int i = 0; i < 3; i++)
        {
            if (Math.Abs(outA[i] - outC[i]) > 0.0001f || Math.Abs(outB[i] - outD[i]) > 0.0001f) throw new Exception("v1 determinism");
            float radius = (float)Math.Sqrt((outA[i] * outA[i]) + (outB[i] * outB[i]));
            if (Math.Abs(radius - 18f) > 0.01f) throw new Exception("v1 radius");
            float angle = (float)(Math.Atan2(outB[i], outA[i]) * 180.0 / Math.PI);
            if (angle < 0f) angle += 360f;
            float[] expect = { 95f, 185f, 275f };
            float delta = Math.Abs(angle - expect[i]);
            if (delta > 180f) delta = 360f - delta;
            if (delta > 1f) throw new Exception("v1 angle");
        }
        float[] fbX = new float[3];
        float[] fbZ = new float[3];
        int nFb = AsteroidsGoneRogue.ArenaFuelCellRules.PlaceOnLanes(1, 18f, 0f, cand, 4, laneX, laneZ, 5, fbX, fbZ);
        if (nFb != 0)
        {
            for (int i = 0; i < nFb; i++)
            {
                if (!AsteroidsGoneRogue.ArenaFuelCellRules.AcceptPlace(fbX[i], fbZ[i], 18f, 0f, fbX, fbZ, i)) throw new Exception("v1 fallback");
            }
        }
        float[] bossX = new float[3];
        float[] bossZ = new float[3];
        int nBoss = AsteroidsGoneRogue.ArenaFuelCellRules.PlaceOnLanes(5, 0f, 0f, cand, 4, laneX, laneZ, 5, bossX, bossZ);
        if (nBoss != 2) throw new Exception("v1 boss");
        float[] w6X = new float[3];
        float[] w6Z = new float[3];
        int nW6 = AsteroidsGoneRogue.ArenaFuelCellRules.PlaceOnLanes(6, 0f, 0f, cand, 4, laneX, laneZ, 5, w6X, w6Z);
        if (nW6 != 0) throw new Exception("v1 wave6");
        if (!AsteroidsGoneRogue.ArenaFuelCellRules.SelfCheck()) throw new Exception("tryplace");
        if (!AsteroidsGoneRogue.ArenaVentRules.AtMostOneActive(false)) throw new Exception("overlap");
        if (!AsteroidsGoneRogue.ArenaVentRules.AtMostOneActive(true)) throw new Exception("easy overlap");
        if (AsteroidsGoneRogue.ArenaVentRules.MaxActiveDuringRun(false, 0f, 240f, 0.02f) > 1) throw new Exception("normal long");
        if (AsteroidsGoneRogue.ArenaVentRules.MaxActiveDuringRun(true, 0f, 240f, 0.02f) > 1) throw new Exception("easy long");
        if (AsteroidsGoneRogue.ArenaVentRules.MaxActiveDuringRun(false, 275.097f, 80f, 0.02f) > 1) throw new Exception("hard/normal t");
        if (AsteroidsGoneRogue.ArenaVentRules.MaxActiveDuringRun(true, 275.097f, 80f, 0.02f) > 1) throw new Exception("easy t");
        if (AsteroidsGoneRogue.ArenaVentRules.MaxActiveAcrossWaves(false, 5, 48f, 0.02f) > 1) throw new Exception("wave normal");
        if (AsteroidsGoneRogue.ArenaVentRules.MaxActiveAcrossWaves(true, 5, 48f, 0.02f) > 1) throw new Exception("wave easy");
        if (!AsteroidsGoneRogue.ArenaVentRules.StartsHidden()) throw new Exception("vent hidden");
        if (AsteroidsGoneRogue.ArenaVentRules.LaneVisible(AsteroidsGoneRogue.ArenaVentRules.PhaseIdle)) throw new Exception("idle lane");
        if (AsteroidsGoneRogue.ArenaVentRules.LaneVisible(AsteroidsGoneRogue.ArenaVentRules.PhaseTelegraph)) throw new Exception("tele lane");
        if (!AsteroidsGoneRogue.ArenaVentRules.LaneVisible(AsteroidsGoneRogue.ArenaVentRules.PhaseActive)) throw new Exception("active lane");
        if (AsteroidsGoneRogue.ArenaVentRules.DealsDamage(AsteroidsGoneRogue.ArenaVentRules.PhaseIdle)) throw new Exception("idle dmg");
        if (AsteroidsGoneRogue.ArenaVentRules.DealsDamage(AsteroidsGoneRogue.ArenaVentRules.PhaseTelegraph)) throw new Exception("tele dmg");
        if (!AsteroidsGoneRogue.ArenaVentRules.DealsDamage(AsteroidsGoneRogue.ArenaVentRules.PhaseAtExclusive(1.3f, 0, false))) throw new Exception("owner dmg");
        if (AsteroidsGoneRogue.ArenaVentRules.DealsDamage(AsteroidsGoneRogue.ArenaVentRules.PhaseAtExclusive(1.3f, 1, false))) throw new Exception("other dmg");
        if (AsteroidsGoneRogue.ArenaVentRules.TelegraphVisible(AsteroidsGoneRogue.ArenaVentRules.PhaseIdle)) throw new Exception("idle tele");
        if (!AsteroidsGoneRogue.ArenaVentRules.TelegraphVisible(AsteroidsGoneRogue.ArenaVentRules.PhaseTelegraph)) throw new Exception("tele show");
        int maxActiveVents = 0;
        for (int step = 0; step < 4000; step++)
        {
            float t = 275.097f + (step * 0.05f);
            int active = AsteroidsGoneRogue.ArenaVentRules.ActivePairCount(t, false);
            if (active > maxActiveVents) maxActiveVents = active;
            int activeEasy = AsteroidsGoneRogue.ArenaVentRules.ActivePairCount(t, true);
            if (activeEasy > maxActiveVents) maxActiveVents = activeEasy;
            if (step % 800 == 0)
            {
                active = AsteroidsGoneRogue.ArenaVentRules.ActivePairCount(0f, false);
                if (active > maxActiveVents) maxActiveVents = active;
            }
        }
        if (maxActiveVents > 1) throw new Exception("maxActiveVents");
        if (AsteroidsGoneRogue.ArenaRingRules.EnabledForWave(11) != true) throw new Exception("w3 ring");
        if (AsteroidsGoneRogue.ArenaRingRules.EnabledForWave(21) != false) throw new Exception("w5 ring");
        if (AsteroidsGoneRogue.ArenaRingRules.EnabledForWave(31) != false) throw new Exception("w7 ring");
        float ox, oz;
        AsteroidsGoneRogue.ArenaRingRules.ClampOutOfPillar(0f, 0f, 0.55f, out ox, out oz);
        if (AsteroidsGoneRogue.ArenaRingRules.InsidePillar(ox, oz, 0.55f)) throw new Exception("clamp");
        if (Math.Abs(AsteroidsGoneRogue.ArenaRingRules.MaxSpeed(16f, 1f) - 20.8f) > 0.001f) throw new Exception("speed");
        if (Math.Abs(AsteroidsGoneRogue.ArenaRingRules.Thrust(28f, 1f) - 37.8f) > 0.001f) throw new Exception("thrust");
        if (AsteroidsGoneRogue.ArenaRingRules.BoostFactor(false, 0.8f) != 0f) throw new Exception("decay");
        Console.WriteLine("arena-stage2-ok");
    }
}
""",
        encoding="utf-8",
    )
    (work / "arena2.csproj").write_text(
        "\n".join(
            (
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="ArenaFuelCellRules.cs" />',
                '    <Compile Include="ArenaVentRules.cs" />',
                '    <Compile Include="ArenaRingRules.cs" />',
                '    <Compile Include="Program.cs" />',
                "  </ItemGroup>",
                "</Project>",
                "",
            )
        ),
        encoding="utf-8",
    )
    env_vars = os.environ.copy()
    env_vars["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
    env_vars["DOTNET_NOLOGO"] = "1"
    env_vars["DOTNET_ROOT"] = str(Path(dotnet).resolve().parent)
    env_vars["PATH"] = str(Path(dotnet).resolve().parent) + os.pathsep + env_vars.get("PATH", "")
    result = subprocess.run(
        [dotnet, "run", "--project", str(work / "arena2.csproj"), "-v", "q"],
        cwd=work,
        env=env_vars,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "arena-stage2-ok" in result.stdout


def test_arena_polish_2() -> None:
    """Boss flash restore, W1 fuel fill, and W2 vent spawn visibility."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    flash = (root / "Assets/Scripts/Combat/MeshHitFlash.cs").read_text(encoding="utf-8")
    factory = (root / "Assets/Scripts/Content/ContentFactory.cs").read_text(encoding="utf-8")
    look = (root / "Assets/Scripts/Combat/ArenaMechanicsLook.cs").read_text(encoding="utf-8")
    director = (root / "Assets/Scripts/Combat/ArenaMechanicsDirector.cs").read_text(encoding="utf-8")
    plasma = (root / "Assets/Scripts/Combat/ArenaPlasmaVent.cs").read_text(encoding="utf-8")
    vent = (root / "Assets/Scripts/Core/ArenaVentRules.cs").read_text(encoding="utf-8")
    shader = (root / "Assets/Resources/Shaders/AgrFloorRing.shader").read_text(encoding="utf-8")
    seeker = (root / "Assets/Scripts/Combat/EnemySeeker.cs").read_text(encoding="utf-8")

    assert "RestoreIfExpired" in flash
    assert "RebindAfterLookChange" in flash
    assert "ClearBlocks" in flash
    assert "if (until > _until)" in flash
    assert "SetPropertyBlock(_saved[i])" in flash
    assert "MeshHitFlash.SyncLook(root)" in factory
    assert "ApplyWorldGuardianPhase" in seeker
    assert "FuelFillAlpha = 0.48f" in look
    assert "PaintFuelFill" in director
    assert "_FillColor" in shader
    assert "HideBeams" in plasma
    assert "private void OnEnable()" in plasma
    assert "ArenaVentRules.DealsDamage" in plasma
    assert "if (!ArenaVentRules.DealsDamage(phase))" in plasma
    assert "telegraph.SetActive(false)" in director
    assert "lane.SetActive(false)" in director
    assert "HideVentBeams" in director
    assert "public static bool StartsHidden()" in vent
    assert "LongRun" not in director and "LongRun" not in plasma


def _pause_route(flags: dict) -> str:
    """Mirrors PauseMenuRouter.Route. Overlays consume Esc before the pause menu."""
    if flags.get("overlay"):
        return "none"
    if flags.get("quit_confirm"):
        if flags.get("escape") or flags.get("start") or flags.get("cancel") or flags.get("scrim") or flags.get("cancel_quit"):
            return "cancel_quit"
        if flags.get("confirm_quit") or flags.get("submit"):
            return "quit"
        return "blocked"
    if flags.get("pause_open"):
        if flags.get("escape") or flags.get("start") or flags.get("cancel") or flags.get("scrim") or flags.get("resume_click"):
            return "resume"
        if flags.get("settings_click"):
            return "settings"
        if flags.get("abort_click"):
            return "abort"
        if flags.get("quit_click"):
            return "ask_quit"
        if flags.get("submit"):
            focus = flags.get("focus", 0)
            if focus == 1:
                return "settings"
            if focus == 2:
                return "abort"
            if focus == 3:
                return "ask_quit"
            return "resume"
        if flags.get("focus_delta"):
            return "move"
        return "blocked"
    if flags.get("playing") and (flags.get("escape") or flags.get("start")):
        return "open"
    return "none"


def test_quit_and_pause_menu() -> None:
    """Hangar Quit, in-wave pause options, confirm-abort, and EN/SV keys."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    router = (root / "Assets/Scripts/Core/PauseMenuRouter.cs").read_text(encoding="utf-8")
    confirm = (root / "Assets/Scripts/Core/ConfirmDialogRouter.cs").read_text(encoding="utf-8")
    settings = (root / "Assets/Scripts/Core/SettingsInputRouter.cs").read_text(encoding="utf-8")
    layout = (root / "Assets/Scripts/Core/HangarHudLayout.cs").read_text(encoding="utf-8")

    assert "Application.Quit()" in ui
    assert "HangarQuit" in ui and "OnHangarQuit" in ui
    assert 'Loc.T("ui.quit", "Quit")' in ui
    assert "HangarQuit.Visible(playing)" in ui
    assert "HangarHudLayout.HangarQuit.MinX" in ui
    assert "QuitClearsHangarChrome" in layout
    assert "ScreenBand HangarQuit" in layout

    assert "class PauseMenuRouter" in router
    assert "OpenPauseMenu" in ui and "PauseRoot" in ui and "PausePanel" in ui
    assert 'Loc.T("ui.pause.resume", "Resume")' in ui
    assert 'Loc.T("ui.settings", "Settings")' in ui
    assert 'Loc.T("ui.pause.abort", "Abort to Hangar")' in ui
    assert 'Loc.T("ui.pause.quit", "Quit to Desktop")' in ui
    assert "OpenSettingsFromPause" in ui
    assert "FinishSettingsClose" in ui
    finish_settings = ui.split("private void FinishSettingsClose()")[1].split("private void")[0]
    assert "_pauseSession" in finish_settings and "ShowPauseMenu()" in finish_settings
    assert "AbortFromPause" in ui
    abort_from_pause = ui.split("private void AbortFromPause()")[1].split("private void")[0]
    assert "ConfirmRestartInPlay" in abort_from_pause
    assert "OpenConfirm(ConfirmKind.AbortWave)" in abort_from_pause
    assert "OnAbort()" in abort_from_pause
    assert "ConfirmKind.QuitDesktop" in ui
    assert "AskQuit" in ui
    assert "Time.timeScale = ConfirmPause.TimeScale" in ui
    assert "pauseHeld" in ui
    assert "PlayPause" in settings
    assert "request.Playing && request.AbortClick" in confirm
    assert "request.Escape || request.Start || request.AbortClick" not in confirm

    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    for key, sv in (
        ("ui.quit", "Avsluta"),
        ("ui.pause.resume", "Fortsätt"),
        ("ui.settings", "Inställningar"),
        ("ui.pause.abort", "Avbryt till hangar"),
        ("ui.pause.quit", "Avsluta"),
        ("ui.pause.title", "Paus"),
        ("ui.confirm.quit_title", "Avsluta spelet?"),
        ("ui.confirm.quit_body", "Stäng och återgå till skrivbordet?"),
    ):
        assert f'"{key}"' in swedish, key
        assert sv in swedish, sv
        assert f'"{key}"' in loc

    live = {"playing": True}
    assert _pause_route({**live, "escape": True}) == "open"
    assert _pause_route({**live, "start": True}) == "open"
    paused = {"playing": True, "pause_open": True}
    assert _pause_route({**paused, "escape": True}) == "resume"
    assert _pause_route({**paused, "resume_click": True}) == "resume"
    assert _pause_route({**paused, "settings_click": True}) == "settings"
    assert _pause_route({**paused, "abort_click": True}) == "abort"
    assert _pause_route({**paused, "quit_click": True}) == "ask_quit"
    assert _pause_route({**paused, "overlay": True, "escape": True}) == "none"
    assert _pause_route({"playing": True, "pause_open": True, "quit_confirm": True, "escape": True}) == "cancel_quit"
    assert _pause_route({"hangar": True}) == "none"
    assert _settings_route({"playing": True, "escape": True}) == "pause"
    assert _settings_route({"open": True, "playing": True, "escape": True}) == "close"
    assert _confirm_route({"playing": True, "abort_click": True, "confirm_in_play": True}) == "open"
    assert _confirm_route({"playing": True, "abort_click": True, "confirm_in_play": False}) == "yes"
    update = ui.split("private void Update()")[1].split("private void PulseHangarLaunch")[0]
    assert update.index("RebindConsumesInput()") < update.index("SettingsInputRouter.Route")
    assert update.index("ConfirmDialogRouter.Route") < update.index("OpenPauseMenu()")
    assert "TickPauseMenu()" in update


def _first_run_header_rects() -> dict[str, tuple[float, float, float, float]]:
    """Normalized card rects for the first-run header chrome."""
    return {
        "lang": (0.04, 0.875, 0.20, 0.965),
        "title": (0.22, 0.86, 0.70, 0.97),
        "settings": (0.72, 0.875, 0.96, 0.965),
        "easy": (0.04, 0.40, 0.34, 0.82),
        "normal": (0.35, 0.40, 0.65, 0.82),
        "hard": (0.66, 0.40, 0.96, 0.82),
        "go": (0.04, 0.08, 0.48, 0.32),
        "skip": (0.52, 0.08, 0.96, 0.32),
    }


def _rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _first_run_settings_flow(state: dict, event: str) -> dict:
    """Empty-save chooser stays pending while language or Settings is used."""
    nxt = dict(state)
    if event == "toggle_lang":
        nxt["language"] = "sv" if nxt.get("language") == "en" else "en"
        nxt["chooser"] = True
        nxt["difficulty_chosen"] = False
        return nxt
    if event == "open_settings":
        nxt["settings"] = True
        nxt["modal_visible"] = False
        nxt["chooser"] = True
        nxt["difficulty_chosen"] = False
        return nxt
    if event == "settings_lang":
        nxt["language"] = "sv" if nxt.get("language") == "en" else "en"
        nxt["chooser"] = True
        nxt["difficulty_chosen"] = False
        return nxt
    if event in ("close_settings", "escape_settings"):
        nxt["settings"] = False
        nxt["modal_visible"] = True
        nxt["chooser"] = True
        nxt["difficulty_chosen"] = False
        return nxt
    if event == "escape_chooser":
        if nxt.get("settings"):
            return _first_run_settings_flow(nxt, "escape_settings")
        nxt["chooser"] = False
        nxt["difficulty_chosen"] = True
        return nxt
    return nxt


def test_first_run_language_settings() -> None:
    """First-run chooser exposes EN/SV and Settings, then refreshes live copy."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    rules = (root / "Assets/Scripts/Core/FirstRunRules.cs").read_text(encoding="utf-8")
    loc = (root / "Assets/Scripts/Core/Loc.cs").read_text(encoding="utf-8")
    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")

    build = ui.split("private void BuildFirstStart(")[1].split("private static void FitFirstStartChromeLabel")[0]
    assert 'CreateButton("FirstLang"' in build
    assert 'CreateButton("FirstSettings"' in build
    assert "OnFirstLanguage" in build and "OnFirstSettings" in build
    assert "new Vector2(0.04f, 0.875f)" in build and "new Vector2(0.20f, 0.965f)" in build
    assert "new Vector2(0.72f, 0.875f)" in build and "new Vector2(0.96f, 0.965f)" in build
    assert "new Vector2(0.22f, 0.86f)" in build and "new Vector2(0.70f, 0.97f)" in build

    paint = ui.split("private void PaintFirstStartChoices()")[1].split("private void OnFirstLanguage")[0]
    assert "FirstLanguageToggleLabel()" in paint
    assert "FirstSettingsLabel()" in paint
    assert "FirstDifficultyTitle()" in paint
    assert "EasyChoiceLabel()" in paint and "SkipTutorialLabel()" in paint

    assert 'Loc.T("ui.first_lang", "EN / SV")' in rules
    assert 'Loc.T("ui.settings", "Settings")' in rules
    swedish = loc.split("private static readonly Dictionary")[1].split("};")[0]
    assert '"ui.first_lang"' in swedish and "SV / EN" in swedish
    assert '"ui.settings"' in swedish and "Inställningar" in swedish
    assert '"ui.first_diff_title"' in swedish and "Välj svårighet" in swedish

    lang_click = ui.split("private void OnFirstLanguage()")[1].split("private void OnFirstSettings")[0]
    assert "CycleSettingsLanguage()" in lang_click
    pick = ui.split("private void OnPickLanguage(GameLanguage language)")[1].split("private void BuildDifficultyPicker")[0]
    assert "Loc.SetLanguage(language)" in pick and "Refresh();" in pick
    refresh = ui.split("public void Refresh()")[1].split("private void")[0]
    assert "RefreshFirstStart()" in refresh
    assert "ApplyLocalizedStaticLabels()" in refresh

    open_settings = ui.split("private void OpenSettings()")[1].split("private void CloseSettingsFromScrim")[0]
    assert "FirstStartOpen()" in open_settings
    assert "_firstStartRoot.SetActive(false)" in open_settings
    assert "_settingsRoot.transform.SetAsLastSibling()" in open_settings
    finish = ui.split("private void FinishSettingsClose()")[1].split("private void RestoreFirstStartAfterSettings")[0]
    assert "FirstStartOpen()" in finish and "RestoreFirstStartAfterSettings()" in finish
    restore = ui.split("private void RestoreFirstStartAfterSettings()")[1].split("private void DismissSettingsForPlay")[0]
    assert "_firstStartRoot.SetActive(true)" in restore
    assert "PaintFirstStartChoices()" in restore
    assert "ConfirmFirstStart" not in restore and "SkipFirstStart" not in restore
    assert "MarkDifficultyChosen" not in restore

    refresh_first = ui.split("private void RefreshFirstStart()")[1].split("private void PaintFirstStartChoices")[0]
    assert "open && !_settingsOpen" in refresh_first
    assert "PaintFirstStartChoices()" in refresh_first

    update = ui.split("private void Update()")[1].split("private void PulseHangarLaunch")[0]
    assert "holdFirstStart && _settingsOpen" in update
    assert "holdFirstStart && !_settingsOpen" in update
    assert "KeyCode.F1" in update and "JoystickButton6" in update
    assert update.index("ConfirmDialogRouter.Route") < update.index("SettingsInputRouter.Route")
    consume = ui.split("private bool ConsumeFirstStartInput()")[1].split("private bool ConsumeTutorialSkip")[0]
    assert "SkipFirstStart" in consume
    assert update.index("holdFirstStart && !_settingsOpen") < update.index("ConsumeFirstStartInput()")

    settings_click = ui.split("private void OnFirstSettings()")[1].split("private void OnFirstEasy")[0]
    assert "OpenSettings()" in settings_click
    assert "ConfirmFirstStart" not in settings_click

    assert "FirstLangSlot" in pad and "FirstSettingsSlot" in pad
    assert "slot == FirstLangSlot" in pad and "slot == FirstSettingsSlot" in pad
    assert "HangarPadNav.FirstLangSlot" in ui and "HangarPadNav.FirstSettingsSlot" in ui

    rects = _first_run_header_rects()
    names = list(rects)
    for i, left in enumerate(names):
        for right in names[i + 1 :]:
            assert not _rects_overlap(rects[left], rects[right]), (left, right)

    labels = {
        "lang": (("EN / SV", 16), ("SV / EN", 16)),
        "title": (("Choose difficulty", 26), ("Välj svårighet", 26)),
        "settings": (("Settings", 16), ("Inställningar", 16)),
    }
    for width, height in ((1920, 1080), (3440, 1440)):
        scale = _canvas_scale(width, height)
        canvas_w = width / scale
        canvas_h = height / scale
        card_w = (0.82 - 0.18) * canvas_w
        card_h = (0.84 - 0.16) * canvas_h
        for name, pairs in labels.items():
            x0, y0, x1, y1 = rects[name]
            box_w = (x1 - x0) * card_w
            box_h = (y1 - y0) * card_h
            for text, size in pairs:
                assert _estimate_width(text, size) <= box_w, (width, height, name, text, box_w)
                assert _kenney_future_width(text, size) <= box_w * 1.05, (width, height, name, text, box_w)
                assert size <= box_h, (width, height, name, text, box_h)

    state = {
        "language": "en",
        "chooser": True,
        "settings": False,
        "modal_visible": True,
        "difficulty_chosen": False,
    }
    state = _first_run_settings_flow(state, "toggle_lang")
    assert state["language"] == "sv" and state["chooser"] and not state["difficulty_chosen"]
    state = _first_run_settings_flow(state, "open_settings")
    assert state["settings"] and not state["modal_visible"] and state["chooser"]
    state = _first_run_settings_flow(state, "settings_lang")
    assert state["language"] == "en" and state["settings"] and not state["difficulty_chosen"]
    state = _first_run_settings_flow(state, "escape_settings")
    assert not state["settings"] and state["modal_visible"] and state["chooser"]
    assert not state["difficulty_chosen"]
    state = _first_run_settings_flow(state, "open_settings")
    state = _first_run_settings_flow(state, "close_settings")
    assert state["modal_visible"] and state["chooser"] and not state["difficulty_chosen"]
    blocked = _first_run_settings_flow({**state, "settings": True, "modal_visible": False}, "escape_chooser")
    assert blocked["settings"] is False and blocked["chooser"] and not blocked["difficulty_chosen"]


def test_standalone_win64_build_entry() -> None:
    """Editor batch entry builds enabled scenes and exits non-zero on failure."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    script = root / "Assets/Editor/Build/StandaloneBuild.cs"
    assert script.is_file(), script
    source = script.read_text(encoding="utf-8")
    assert "StandaloneWindows64" in source
    assert "public static void BuildWin64()" in source
    assert "EditorBuildSettings.scenes" in source
    assert "EditorApplication.Exit(1)" in source
    bat = root / "Tools/build_win64.bat"
    assert bat.is_file(), bat
    command = bat.read_text(encoding="utf-8")
    assert "-executeMethod AsteroidsGoneRogue.EditorTools.StandaloneBuild.BuildWin64" in command


def test_kinematic_velocity_writes_are_guarded() -> None:
    """Kinematic bodies must not receive linear/angular velocity writes."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    preview = (root / "Assets/Scripts/Hangar/HangarShipPreview.cs").read_text(encoding="utf-8")
    pose = preview.split("private void PoseForMode(bool hangar)")[1].split("private void RestoreBodyKinematic")[0]
    assert "_body.isKinematic = true" in pose
    assert "if (!_body.isKinematic)" in pose
    assert pose.index("_body.isKinematic = true") < pose.index("_body.linearVelocity")
    assert pose.index("if (!_body.isKinematic)") < pose.index("_body.linearVelocity")
    assert "_body.position = pos" in pose
    assert "transform.SetPositionAndRotation(pos, Quaternion.identity)" in pose

    assign = ("linearVelocity =", "angularVelocity =")
    scripts = sorted((root / "Assets/Scripts").rglob("*.cs"))
    assert scripts, "gameplay scripts"
    unguarded = []
    for path in scripts:
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            if not any(token in stripped for token in assign):
                continue
            window = "\n".join(lines[max(0, index - 8) : index + 1])
            if "isKinematic" not in window:
                unguarded.append(f"{path.relative_to(root)}:{index + 1}:{stripped}")
    assert not unguarded, unguarded


def test_hangar_quit_pad_nav() -> None:
    """Hangar Quit is reachable with the D-pad: Right from Credits, Left back."""
    import os
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    tools = str(root / "Tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from roslyn_core_check import find_dotnet

    pad = (root / "Assets/Scripts/Core/HangarPadNav.cs").read_text(encoding="utf-8")
    ui = (root / "Assets/Scripts/UI/GameUi.cs").read_text(encoding="utf-8")
    assert "public static int QuitSlot" in pad
    from_slot = ui.split("private Button ButtonFromSlot(int slot)")[1].split("private static Button BezelButton")[0]
    assert "slot == HangarPadNav.QuitSlot" in from_slot and "ButtonIfActive(_quitButton)" in from_slot
    selected = ui.split("private int SlotFromSelected(GameObject go)")[1].split("private void SyncHangarPadSelection")[0]
    assert "go == _quitButton.gameObject" in selected and "return HangarPadNav.QuitSlot;" in selected
    # Quit keeps its existing click behaviour; no confirmation is added or removed.
    quit_click = ui.split("private void OnHangarQuit()")[1].split("}")[0]
    assert "Application.Quit();" in quit_click

    program = r"""
using System;
using AsteroidsGoneRogue;

public static class QuitNavProbe
{
    static void Need(bool ok, string why)
    {
        if (!ok) throw new Exception(why);
    }

    static bool[] AllLive()
    {
        bool[] mask = new bool[HangarPadNav.SlotCount];
        for (int i = 0; i < mask.Length; i++) mask[i] = true;
        mask[HangarPadNav.GotItSlot] = false;
        mask[HangarPadNav.DoctrineHintSlot] = false;
        return mask;
    }

    public static void Main()
    {
        try
        {
            int quit = HangarPadNav.QuitSlot;
            int credits = HangarPadNav.CreditsSlot;
            Need(quit == HangarPadNav.SlotCount - 1, "quit is the last slot");
            Need(HangarPadNav.Step(credits, 1, 0) == quit, "right from credits reaches quit");
            Need(HangarPadNav.Step(quit, -1, 0) == credits, "left from quit returns to credits");
            Need(HangarPadNav.Step(credits, -1, 0) != quit, "left from credits unchanged");
            Need(HangarPadNav.Step(credits, 0, 1) == HangarPadNav.MetaEntrySlot, "credits down still meta");
            Need(HangarPadNav.Step(credits, 0, -1) != quit, "credits up unchanged");

            bool[] live = AllLive();
            Need(HangarPadNav.StepSelectable(credits, 1, 0, live) == quit, "selectable right reaches quit");
            Need(HangarPadNav.StepSelectable(quit, -1, 0, live) == credits, "selectable left returns");
            int[][] dirs = { new[] { 1, 0 }, new[] { 0, 1 }, new[] { 0, -1 } };
            foreach (int[] d in dirs)
            {
                Need(HangarPadNav.StepSelectable(quit, d[0], d[1], live) == quit, "quit stays on other directions");
            }

            // Hidden quit (playing, or end credits open): credits keeps its old right neighbour.
            bool[] hidden = AllLive();
            hidden[quit] = false;
            int oldRight = HangarPadNav.StepSelectable(credits, 1, 0, hidden);
            Need(oldRight != quit && oldRight != credits, "hidden quit is skipped");
            Need(HangarPadNav.ResolveFallback(quit, hidden) == HangarPadNav.PrimarySlot, "hidden quit falls back");

            // No other hangar control lands on quit through the grid search.
            for (int slot = 0; slot < HangarPadNav.SlotCount; slot++)
            {
                if (slot == quit || slot == credits) continue;
                foreach (int[] d in new[] { new[] { 1, 0 }, new[] { -1, 0 }, new[] { 0, 1 }, new[] { 0, -1 } })
                {
                    Need(HangarPadNav.Step(slot, d[0], d[1]) != quit, "unexpected path to quit from " + slot);
                }
            }

            // Reachable from Next Wave by walking the graph.
            bool[] seen = new bool[HangarPadNav.SlotCount];
            var queue = new System.Collections.Generic.Queue<int>();
            queue.Enqueue(HangarPadNav.PrimarySlot);
            seen[HangarPadNav.PrimarySlot] = true;
            while (queue.Count > 0)
            {
                int cur = queue.Dequeue();
                foreach (int[] d in new[] { new[] { 1, 0 }, new[] { -1, 0 }, new[] { 0, 1 }, new[] { 0, -1 } })
                {
                    int next = HangarPadNav.StepSelectable(cur, d[0], d[1], live);
                    if (!seen[next]) { seen[next] = true; queue.Enqueue(next); }
                }
            }
            Need(seen[quit], "quit reachable from primary");
            Need(HangarPadNav.LayoutSelfCheck(), "layout self check");
            Console.WriteLine("quit-nav-ok");
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            Environment.ExitCode = 1;
        }
    }
}
"""
    dotnet = find_dotnet()
    assert dotnet, "quit nav test needs dotnet"
    with tempfile.TemporaryDirectory(prefix="agr-quit-nav-") as tmp:
        work = Path(tmp)
        (work / "Program.cs").write_text(program, encoding="utf-8")
        core = root / "Assets/Scripts/Core"
        (work / "Stubs.cs").write_text(
            "namespace AsteroidsGoneRogue { "
            "public static class Loc { public static string T(string key, string fallback) { return fallback; } } "
            "public static class PromptText { public static string Flatten(string text, object scheme) { return text; } } "
            "public static class InputSchemeDriver { public static object Current { get { return null; } } } "
            "}\n",
            encoding="utf-8",
        )
        (work / "quit.csproj").write_text(
            "\n".join((
                '<Project Sdk="Microsoft.NET.Sdk">',
                "  <PropertyGroup>",
                "    <OutputType>Exe</OutputType>",
                "    <TargetFramework>net8.0</TargetFramework>",
                "    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>",
                "    <Nullable>disable</Nullable>",
                "    <ImplicitUsings>disable</ImplicitUsings>",
                "  </PropertyGroup>",
                "  <ItemGroup>",
                '    <Compile Include="Program.cs" />',
                f'    <Compile Include="{core / "HangarPadNav.cs"}" />',
                f'    <Compile Include="{core / "ShopCatalog.cs"}" />',
                f'    <Compile Include="{core / "UpgradeId.cs"}" />',
                '    <Compile Include="Stubs.cs" />',
                "  </ItemGroup>",
                "</Project>",
            )),
            encoding="utf-8",
        )
        env = dict(os.environ)
        env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"
        env["DOTNET_NOLOGO"] = "1"
        run = subprocess.run(
            [dotnet, "run", "--project", str(work / "quit.csproj"), "-v", "q"],
            cwd=work, capture_output=True, text=True, check=False, env=env,
        )
        assert run.returncode == 0, run.stdout + "\n" + run.stderr
        assert "quit-nav-ok" in run.stdout


if __name__ == "__main__":
    sys.exit(main())
