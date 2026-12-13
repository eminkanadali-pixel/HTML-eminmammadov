export async function GET() {
  return Response.json({
    status: "ok",
    service: "platform-frontend",
    version: "0.1.0",
    time: new Date().toISOString(),
  });
}
