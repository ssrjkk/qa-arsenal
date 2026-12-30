package unit

import (
	"os"
	"os/exec"
	"strings"
	"testing"

	"go-framework-guap/core/utils"
)

func TestHTTPLogsKeepCredentialsAndBodiesPrivate(t *testing.T) {
	// The logger owns its stdout writer at init time, so use the test binary in a
	// subprocess rather than changing global logger state or the public log API.
	if os.Getenv("GUAP_LOGGER_PRIVACY_CHILD") == "1" {
		utils.SetLevel(utils.DEBUG)
		rawURL := "https://demo:synthetic-userinfo@example.invalid/resource?token=synthetic-query#synthetic-fragment"
		headers := map[string]string{
			"Authorization": "synthetic-auth",
			"cookie":        "synthetic-cookie",
			"X-API-KEY":     "synthetic-api-key",
			"Content-Type":  "application/json",
		}
		utils.LogRequest(&utils.RequestLog{Method: "GET", URL: rawURL, Headers: headers, Body: "synthetic-body"})
		utils.LogResponse(&utils.ResponseLog{StatusCode: 400, Body: "synthetic-error-body"}, rawURL)
		if headers["Authorization"] != "synthetic-auth" {
			t.Fatal("redaction mutated caller's headers")
		}
		return
	}
	cmd := exec.Command(os.Args[0], "-test.run=^TestHTTPLogsKeepCredentialsAndBodiesPrivate$")
	cmd.Env = append(os.Environ(), "GUAP_LOGGER_PRIVACY_CHILD=1")
	output, err := cmd.CombinedOutput()
	if err != nil {
		t.Fatalf("logger subprocess failed: %v, %s", err, output)
	}
	got := string(output)
	for _, secret := range []string{"synthetic-userinfo", "synthetic-query", "synthetic-fragment", "synthetic-auth", "synthetic-cookie", "synthetic-api-key", "synthetic-body", "synthetic-error-body"} {
		if strings.Contains(got, secret) {
			t.Error("HTTP log exposed a synthetic private marker")
		}
	}
	for _, safe := range []string{"GET", "example.invalid/resource", "400", "application/json"} {
		if !strings.Contains(got, safe) {
			t.Errorf("HTTP log lost safe context %q", safe)
		}
	}
}
