namespace AsteroidsGoneRogue
{
    public enum PauseMenuAction
    {
        None = 0,
        Open = 1,
        Resume = 2,
        Settings = 3,
        Abort = 4,
        AskQuit = 5,
        Quit = 6,
        CancelQuit = 7,
        MoveFocus = 8,
        Blocked = 9,
    }

    public struct PauseMenuRequest
    {
        public bool PauseOpen;
        public bool QuitConfirmOpen;
        public bool Playing;
        public bool OverlayOpen;
        public bool Escape;
        public bool Start;
        public bool Cancel;
        public bool Submit;
        public bool ResumeClick;
        public bool SettingsClick;
        public bool AbortClick;
        public bool QuitClick;
        public bool ConfirmQuitClick;
        public bool CancelQuitClick;
        public bool Scrim;
        public int Focus;
        public int FocusDelta;
    }

    /// <summary>
    /// In-wave pause menu. Esc/Start opens it on a live wave, Esc resumes,
    /// and a quit confirmation sits one level above the four options.
    /// Settings, abort confirm, and rebind stay overlays: this router
    /// returns None so those panels can consume Esc first.
    /// </summary>
    public static class PauseMenuRouter
    {
        public const int FocusResume = 0;
        public const int FocusSettings = 1;
        public const int FocusAbort = 2;
        public const int FocusQuit = 3;
        public const int FocusCount = 4;

        public static int DefaultFocus()
        {
            return FocusResume;
        }

        public static int MoveFocus(int focus, int delta)
        {
            int next = focus + delta;
            if (next < 0)
            {
                return FocusQuit;
            }

            if (next >= FocusCount)
            {
                return FocusResume;
            }

            return next;
        }

        public static PauseMenuAction Route(PauseMenuRequest request)
        {
            if (request.OverlayOpen)
            {
                return PauseMenuAction.None;
            }

            if (request.QuitConfirmOpen)
            {
                if (request.Escape || request.Start || request.Cancel || request.Scrim || request.CancelQuitClick)
                {
                    return PauseMenuAction.CancelQuit;
                }

                if (request.ConfirmQuitClick || request.Submit)
                {
                    return PauseMenuAction.Quit;
                }

                return PauseMenuAction.Blocked;
            }

            if (request.PauseOpen)
            {
                if (request.Escape || request.Start || request.Cancel || request.Scrim)
                {
                    return PauseMenuAction.Resume;
                }

                if (request.ResumeClick)
                {
                    return PauseMenuAction.Resume;
                }

                if (request.SettingsClick)
                {
                    return PauseMenuAction.Settings;
                }

                if (request.AbortClick)
                {
                    return PauseMenuAction.Abort;
                }

                if (request.QuitClick)
                {
                    return PauseMenuAction.AskQuit;
                }

                if (request.Submit)
                {
                    if (request.Focus == FocusSettings)
                    {
                        return PauseMenuAction.Settings;
                    }

                    if (request.Focus == FocusAbort)
                    {
                        return PauseMenuAction.Abort;
                    }

                    if (request.Focus == FocusQuit)
                    {
                        return PauseMenuAction.AskQuit;
                    }

                    return PauseMenuAction.Resume;
                }

                if (request.FocusDelta != 0)
                {
                    return PauseMenuAction.MoveFocus;
                }

                return PauseMenuAction.Blocked;
            }

            if (request.Playing && (request.Escape || request.Start))
            {
                return PauseMenuAction.Open;
            }

            return PauseMenuAction.None;
        }

        public static bool HoldsWave(bool pauseSession, bool waveLive)
        {
            return pauseSession && waveLive;
        }
    }

    /// <summary>
    /// Hangar-only Quit / Avsluta. Hidden while a wave is live.
    /// </summary>
    public static class HangarQuit
    {
        public static bool Visible(bool playing)
        {
            return !playing;
        }
    }
}
