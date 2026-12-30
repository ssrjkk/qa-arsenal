package utils

import (
	"log"
	"mime"
	"net/url"
	"os"
	"strings"
	"time"
)

type Level int

const (
	DEBUG Level = iota
	INFO
	WARN
	ERROR
)

var (
	loggerLevel = INFO
	logger      = log.New(os.Stdout, "", 0)
)

func SetLevel(level Level) {
	loggerLevel = level
}

func Debug(format string, v ...interface{}) {
	if loggerLevel <= DEBUG {
		logger.Printf("[DEBUG] "+format, v...)
	}
}

func Info(format string, v ...interface{}) {
	if loggerLevel <= INFO {
		logger.Printf("[INFO] "+format, v...)
	}
}

func Warn(format string, v ...interface{}) {
	if loggerLevel <= WARN {
		logger.Printf("[WARN] "+format, v...)
	}
}

func Error(format string, v ...interface{}) {
	if loggerLevel <= ERROR {
		logger.Printf("[ERROR] "+format, v...)
	}
}

type RequestLog struct {
	Method  string
	URL     string
	Headers map[string]string
	Body    string
	Time    time.Time
}

type ResponseLog struct {
	StatusCode int
	Headers    map[string]string
	Body       string
	Duration   time.Duration
}

// safeURLForLog removes credentials and parameters from a URL used for diagnostics.
// Invalid or opaque URLs are not logged verbatim.
func safeURLForLog(raw string) string {
	u, err := url.Parse(raw)
	if err != nil || u.Opaque != "" {
		return "[redacted URL]"
	}
	u.User = nil
	u.RawQuery = ""
	u.ForceQuery = false
	u.Fragment = ""
	u.RawFragment = ""
	return u.String()
}

func safeHeadersForLog(headers map[string]string) map[string]string {
	result := make(map[string]string, len(headers))
	for name, value := range headers {
		result[name] = "[redacted]"
		// Only keep the media type, not its potentially sensitive parameters.
		if strings.EqualFold(name, "Content-Type") {
			if mediaType, _, err := mime.ParseMediaType(value); err == nil {
				result[name] = mediaType
			}
		}
	}
	return result
}

func LogRequest(req *RequestLog) {
	Info("REQUEST: %s %s", req.Method, safeURLForLog(req.URL))
	if len(req.Headers) > 0 {
		Debug("Request Headers: %v", safeHeadersForLog(req.Headers))
	}
	if req.Body != "" {
		Debug("Request Body: [redacted, %d bytes]", len(req.Body))
	}
}

func LogResponse(resp *ResponseLog, rawURL string) {
	Info("RESPONSE [%s]: %d (%v)", safeURLForLog(rawURL), resp.StatusCode, resp.Duration)
	if resp.StatusCode >= 400 {
		Error("Response Body: [redacted, %d bytes]", len(resp.Body))
	}
}
