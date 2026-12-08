import { handleUpload } from "@vercel/blob/client";
export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Method not allowed" });
  }

  const body = typeof req.body === "string" ? JSON.parse(req.body) : req.body;
  const expectedOrigin = `https://${req.headers.host}`;

  // Vercel Blob calls this endpoint again after a completed upload. The SDK
  // verifies that callback; it does not carry the browser's Origin/session.
  if (body?.type === "blob.upload-completed") {
    try {
      const callbackResult = await handleUpload({
        body,
        request: req,
        onBeforeGenerateToken: async () => ({}),
        onUploadCompleted: async () => {},
      });
      return res.status(200).json(callbackResult);
    } catch {
      return res.status(400).json({ error: "Blob completion callback could not be verified." });
    }
  }

  const origin = req.headers.origin;
  if (!origin || origin !== expectedOrigin) {
    return res.status(403).json({ error: "Cross-origin upload requests are not allowed." });
  }

  const cookie = req.headers.cookie || "";
  if (!cookie) return res.status(401).json({ error: "Sign in before uploading a dataset." });

  let session;
  try {
    const response = await fetch(new URL("/api/auth/session/", expectedOrigin), {
      headers: { cookie },
      cache: "no-store",
    });
    if (!response.ok) return res.status(401).json({ error: "Could not verify the SentinelAI session." });
    session = await response.json();
  } catch {
    return res.status(503).json({ error: "Authentication service is temporarily unavailable." });
  }

  const roles = new Set(session.roles || []);
  if (!session.authenticated || !(session.is_staff || roles.has("Administrator") || roles.has("Security Analyst"))) {
    return res.status(403).json({ error: "An Administrator or Security Analyst role is required." });
  }

  try {
    const result = await handleUpload({
      body,
      request: req,
      onBeforeGenerateToken: async (pathname) => {
        const expectedPrefix = `sentinelai/pending/${session.user_id}/`;
        if (!pathname.startsWith(expectedPrefix) || !pathname.toLowerCase().endsWith(".csv")) {
          throw new Error("The upload path is not authorised for this account.");
        }
        return {
          addRandomSuffix: false,
          allowedContentTypes: ["text/csv", "application/vnd.ms-excel", "application/octet-stream"],
          maximumSizeInBytes: 2 * 1024 * 1024 * 1024,
          tokenPayload: JSON.stringify({ userId: session.user_id }),
        };
      },
      onUploadCompleted: async () => {
        // The authenticated Django finalize endpoint performs ownership and
        // private-object existence checks before creating the dataset record.
      },
    });
    return res.status(200).json(result);
  } catch (error) {
    return res.status(400).json({ error: error instanceof Error ? error.message : "Upload token could not be issued." });
  }
}
