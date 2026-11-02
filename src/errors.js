// Stable acquisition error codes. Keep the existing error presentation unchanged.
export const ERROR_MESSAGES = {
  PROFILE_NOT_FOUND:
    "That Letterboxd profile could not be found. Check the username.",
  PRIVATE_PROFILE:
    "This profile’s diary requires private access. A public diary is needed.",
  LETTERBOXD_BLOCKED:
    "Letterboxd returned an access challenge. Your profile may still be public; please try again later.",
  LETTERBOXD_TIMEOUT: "Letterboxd took too long to respond. Please retry.",
  LETTERBOXD_CHANGED:
    "We couldn’t read this public diary right now. Letterboxd’s page format may have changed.",
  LETTERBOXD_UNAVAILABLE:
    "Letterboxd is temporarily unavailable. Please retry later.",
  TMDB_ERROR:
    "Film details are unavailable from TMDB. Your diary statistics may still be available.",
  BROWSER_UNAVAILABLE:
    "The server’s browser could not start. Please check the backend setup.",
  INTERNAL_ERROR: "We could not assemble your annual. Please try again.",
};

export function errorMessage(error) {
  if (typeof error === "string") return error;
  if (!error || typeof error !== "object")
    return "The server is unavailable. Please try again.";
  if (error.code === "NO_DIARY_ENTRIES")
    return error.message || "No diary entries were found for the selected year.";
  return (
    ERROR_MESSAGES[error.code] ||
    error.message ||
    "The server is unavailable. Please try again."
  );
}

export class APIError extends Error {
  constructor(error) {
    super(errorMessage(error));
    this.name = "APIError";
    this.code = error?.code || "INTERNAL_ERROR";
  }
}
