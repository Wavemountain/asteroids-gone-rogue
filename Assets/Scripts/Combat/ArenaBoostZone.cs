using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// World 3 floor mark for one boost pad. Gameplay bonus lives on the ship.
    /// </summary>
    public sealed class ArenaBoostZone : MonoBehaviour
    {
        public int Index;
        private Transform _mark;
        private bool _playerInside;

        public void Bind(Transform mark)
        {
            _mark = mark;
        }

        private void Update()
        {
            if (_mark != null)
            {
                float pulse = 0.96f + (0.04f * Mathf.Sin((Time.time * 3.1f) + Index));
                _mark.localScale = new Vector3(
                    ArenaRingRules.BoostRadius * 2f * pulse,
                    0.025f,
                    ArenaRingRules.BoostRadius * 2f * pulse);
            }

            GameObject player = GameObject.FindGameObjectWithTag(GameTags.Player);
            bool inside = player != null
                && ArenaRingRules.InsideBoost(player.transform.position.x, player.transform.position.z)
                && PlanarNear(player.transform.position);
            if (inside && !_playerInside && AudioCues.Instance != null)
            {
                AudioCues.Instance.PlayPickupMinor();
            }

            _playerInside = inside;
        }

        private bool PlanarNear(Vector3 point)
        {
            float cx;
            float cz;
            ArenaRingRules.BoostCenter(Index, out cx, out cz);
            float dx = point.x - cx;
            float dz = point.z - cz;
            return (dx * dx) + (dz * dz) <= (ArenaRingRules.BoostRadius * ArenaRingRules.BoostRadius) + 0.0001f;
        }
    }
}
