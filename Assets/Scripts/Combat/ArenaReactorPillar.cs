using UnityEngine;

namespace AsteroidsGoneRogue
{
    /// <summary>
    /// World 3 central reactor. Solid collider plus the shared clamp used by
    /// ships, enemies, asteroids, and shots.
    /// </summary>
    public sealed class ArenaReactorPillar : MonoBehaviour
    {
        private void OnTriggerEnter(Collider other)
        {
            Block(other);
        }

        private void OnCollisionEnter(Collision collision)
        {
            if (collision != null)
            {
                Block(collision.collider);
            }
        }

        private static void Block(Collider other)
        {
            if (other == null)
            {
                return;
            }

            Projectile shot = other.GetComponentInParent<Projectile>();
            if (shot != null)
            {
                shot.Retire();
            }
        }
    }
}
