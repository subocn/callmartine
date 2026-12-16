# Callmartine Toggle

Adds a Callmartine control to Paseo: in the composer row on desktop, as a labelled pill right above the composer on phones, plus a sidebar entry and a settings screen with a labelled switch. Flip it to switch Callmartine mode on or off without leaving the chat.

The state is stored in the shared Callmartine preferences file (`.opencode/cfg/user_prefs.json`) under `preferences.callmartine_mode`, so the Paseo control and the Callmartine command-line tools always agree. The plugin finds that file automatically in the Callmartine workspace that Paseo knows about; set the path in the plugin settings to override it, for example when the workspace lives somewhere else.
