using UnityEngine;

namespace AsteroidsGoneRogue
{
    [RequireComponent(typeof(Rigidbody))]
    public sealed class ShipController : MonoBehaviour
    {
        public const float Thrust = 28f;
        public const float MaxSpeed = 16f;
        public const float TurnDegreesPerSecond = 480f;
        public const float PlayHeight = 0.4f;

        private Rigidbody _body;
        private ShipShooter _shooter;
        private Camera _camera;
        private bool _inputEnabled;
        private bool _padAim;
        private bool _boostInside;
        private float _boostExitAt = -999f;
        private float _turnRate;
        private float _turnRateVel;

        public ShipHealth Health { get; private set; }
        public ShipShooter Shooter { get; private set; }
        public ShipVisuals Visuals { get; private set; }

        public void Bind(ShipHealth health, ShipShooter shooter, ShipVisuals visuals, Camera camera)
        {
            Health = health;
            _shooter = shooter;
            Shooter = shooter;
            Visuals = visuals;
            _camera = camera;
            _body = GetComponent<Rigidbody>();
        }

        public void SetInputEnabled(bool enabled)
        {
            _inputEnabled = enabled;
            if (!enabled)
            {
                if (_body != null && !_body.isKinematic)
                {
                    _body.linearVelocity = Vector3.zero;
                    _body.angularVelocity = Vector3.zero;
                }

                if (_shooter != null)
                {
                    _shooter.CancelCharge();
                }

                _turnRate = 0f;
                _turnRateVel = 0f;
            }
        }

        public void ResetForWave(LoadoutState loadout)
        {
            ResetForWave(loadout, true, false);
        }

        public void ResetForWave(LoadoutState loadout, bool refillHull)
        {
            ResetForWave(loadout, refillHull, false);
        }

        public void ResetForWave(LoadoutState loadout, bool refillHull, bool applyWaveShield)
        {
            transform.SetPositionAndRotation(new Vector3(0f, PlayHeight, 0f), Quaternion.identity);
            GameManager game = GameManager.Live;
            if (game != null && game.Session != null && game.Session.Phase == GamePhase.Playing)
            {
                ArenaMechanicsDirector.PlacePlayer(transform, game.Session.WaveIndex);
            }

            _boostInside = false;
            _boostExitAt = -999f;
            _turnRate = 0f;
            _turnRateVel = 0f;
            if (_body != null && !_body.isKinematic)
            {
                _body.linearVelocity = Vector3.zero;
                _body.angularVelocity = Vector3.zero;
            }

            if (Health != null)
            {
                Health.ResetForWave(loadout, refillHull, applyWaveShield);
            }

            if (Visuals != null)
            {
                Visuals.SetPresented(true);
            }

            if (_shooter != null)
            {
                _shooter.SyncFromLoadout();
            }
        }

        /// <summary>
        /// Pause flight input without dumping speed or a Rail charge.
        /// Real aborts still use <see cref="SetInputEnabled"/>, which zeros
        /// velocity and cancels the charge.
        /// </summary>
        public void SetInputPaused(bool paused)
        {
            _inputEnabled = !paused;
        }

        private void LateUpdate()
        {
            ContactBlob.Attach(transform);
        }

        private void Update()
        {
            if (!_inputEnabled)
            {
                return;
            }

            Aim();
            if (GamepadInput.CyclePressed())
            {
                _shooter.CycleFireMode(1);
            }
            else if (GamepadInput.CyclePrevPressed())
            {
                _shooter.CycleFireMode(-1);
            }

            if (_shooter != null && _shooter.ChargesPrimary)
            {
                _shooter.TickRailCharge(GamepadInput.FireHeld());
            }
            else if (GamepadInput.FireHeld())
            {
                _shooter.TryFire();
            }

            if (GamepadInput.UtilityHeld())
            {
                _shooter.TryFireUtility();
            }
        }

        private void FixedUpdate()
        {
            if (!_inputEnabled || _body == null)
            {
                if (AudioCues.Instance != null)
                {
                    AudioCues.Instance.SetThrust(0f);
                }

                return;
            }

            Vector2 stick = GamepadInput.MoveStick();
            Vector3 input = new Vector3(stick.x, 0f, stick.y);
            if (input.sqrMagnitude > 1f)
            {
                input.Normalize();
            }

            if (AudioCues.Instance != null)
            {
                AudioCues.Instance.SetThrust(input.magnitude);
            }

            float moveScale = BoonHooks.MovePercent / 100f;
            if (moveScale < 0.1f)
            {
                moveScale = 0.1f;
            }

            float boost = 0f;
            if (ArenaMechanicsDirector.RingActive)
            {
                bool inside = ArenaRingRules.InsideBoost(transform.position.x, transform.position.z);
                if (inside)
                {
                    _boostInside = true;
                    _boostExitAt = Time.time;
                }
                else if (_boostInside)
                {
                    _boostInside = false;
                    _boostExitAt = Time.time;
                }

                float sinceExit = _boostInside ? 0f : Time.time - _boostExitAt;
                boost = ArenaRingRules.BoostFactor(inside, sinceExit);
            }

            float thrust = ArenaRingRules.Thrust(Thrust, boost) * moveScale;
            _body.AddForce(input * thrust, ForceMode.Acceleration);
            float tail = ArenaRingRules.Tailwind(boost, input.x, input.z, transform.position.x, transform.position.z);
            if (tail > 0f && input.sqrMagnitude > 0.01f)
            {
                _body.AddForce(input.normalized * tail, ForceMode.Acceleration);
            }

            float speedCap = ArenaRingRules.MaxSpeed(MaxSpeed, boost) * moveScale;
            if (!_body.isKinematic && _body.linearVelocity.sqrMagnitude > speedCap * speedCap)
            {
                _body.linearVelocity = _body.linearVelocity.normalized * speedCap;
            }

            ClampToArena();
            ArenaMechanicsDirector.PushOut(transform, ShipHitbox.Radius);
        }

        private void Aim()
        {
            Vector2 padAim = GamepadInput.AimStick();
            if (StickFeel.AimActive(GamepadInput.AimRawMagnitude()) && padAim.sqrMagnitude > 0.01f)
            {
                _padAim = true;
                AimDirection(new Vector3(padAim.x, 0f, padAim.y));
                return;
            }

            Vector2 padMove = GamepadInput.PadMoveStick();
            Vector2 padAimMove = GamepadInput.PadAimStick();
            if (StickFeel.AimActive(GamepadInput.PadMoveRawMagnitude())
                && (padAimMove.sqrMagnitude > 0.01f || padMove.sqrMagnitude > 0.01f))
            {
                _padAim = true;
                AimDirection(new Vector3(padAimMove.x, 0f, padAimMove.y));
                return;
            }

            if (GamepadInput.MouseDelta().sqrMagnitude > 0.0001f || Input.GetMouseButton(0))
            {
                _padAim = false;
            }

            if (!_padAim)
            {
                AimAtMouse();
            }
        }

        private void AimDirection(Vector3 dir)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.04f)
            {
                return;
            }

            Quaternion target = Quaternion.LookRotation(dir.normalized, Vector3.up);
            TurnToward(target);
        }

        private void AimAtMouse()
        {
            if (_camera == null)
            {
                return;
            }

            Ray ray = _camera.ScreenPointToRay(Input.mousePosition);
            Plane plane = new Plane(Vector3.up, transform.position);
            float enter;
            if (!plane.Raycast(ray, out enter))
            {
                return;
            }

            Vector3 point = ray.GetPoint(enter);
            Vector3 dir = point - transform.position;
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.05f)
            {
                return;
            }

            Quaternion target = Quaternion.LookRotation(dir.normalized, Vector3.up);
            TurnToward(target);
        }

        private void TurnToward(Quaternion target)
        {
            float turnScale = SettingsState.TurnSpeedScale;
            float maxRate = TurnDegreesPerSecond * turnScale;
            _turnRate = StickFeel.ApproachTurnRate(_turnRate, maxRate, Time.deltaTime, ref _turnRateVel);
            _turnRate = StickFeel.ClampTurnRate(_turnRate, maxRate);
            float step = _turnRate * Time.deltaTime;
            if (step < 0f)
            {
                step = 0f;
            }

            transform.rotation = Quaternion.RotateTowards(
                transform.rotation,
                target,
                step);
        }

        private void ClampToArena()
        {
            Vector3 pos = transform.position;
            pos.y = PlayHeight;
            Vector3 vel = _body.linearVelocity;
            float ox;
            float oz;
            float ovx;
            float ovz;
            ArenaEdge.Push(
                ArenaShapeCatalog.Active,
                pos.x,
                pos.z,
                vel.x,
                vel.z,
                ArenaEdge.MaxAccel,
                Time.fixedDeltaTime,
                out ox,
                out oz,
                out ovx,
                out ovz);
            pos.x = ox;
            pos.z = oz;
            transform.position = pos;
            _body.position = pos;
            vel.x = ovx;
            vel.z = ovz;
            vel.y = 0f;
            if (!_body.isKinematic)
            {
                _body.linearVelocity = vel;
            }
        }
    }
}
