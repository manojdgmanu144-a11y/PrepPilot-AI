import { create } from 'zustand'
import { persist } from 'zustand/middleware'

/**
 * Global profile store.
 * Persists profile ID to localStorage so the user stays "logged in" across refreshes.
 * Stores only the profile ID and a minimal display snapshot — not the full object.
 */
export const useProfileStore = create(
  persist(
    (set) => ({
      profileId: null,         // number | null
      profileName: '',         // display name
      profileRole: '',         // target_role string
      hasResume: false,

      setProfile: (profile) =>
        set({
          profileId: profile.id,
          profileName: profile.name,
          profileRole: profile.target_role,
          hasResume: profile.has_resume,
        }),

      updateHasResume: (val) => set({ hasResume: val }),

      clearProfile: () =>
        set({ profileId: null, profileName: '', profileRole: '', hasResume: false }),
    }),
    {
      name: 'preppilot-profile',
      partialize: (state) => ({
        profileId: state.profileId,
        profileName: state.profileName,
        profileRole: state.profileRole,
        hasResume: state.hasResume,
      }),
    }
  )
)
