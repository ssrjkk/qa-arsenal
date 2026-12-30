package unit

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"go-framework-guap/core/base"
	apierrors "go-framework-guap/core/errors"
)

func TestClientCanceledContextDoesNotRetry(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	calls := 0
	client := base.NewClient(base.Config{
		BaseURL:        "http://127.0.0.1:1",
		MaxRetries:     1,
		RetryDelay:     time.Millisecond,
		RetryCondition: func(*http.Response, error) bool { calls++; return true },
	})
	_, err := client.Get(ctx, "/fixture", nil)
	if !errors.Is(err, context.Canceled) || apierrors.IsRetryable(err) || calls != 0 {
		t.Fatalf("canceled context must not be retried: err=%v, retry checks=%d", err, calls)
	}
}

func TestClientCancellationStopsRetryWait(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusServiceUnavailable)
	}))
	defer srv.Close()
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	client := base.NewClient(base.Config{
		BaseURL:        srv.URL,
		MaxRetries:     1,
		RetryDelay:     2 * time.Second,
		RetryCondition: func(*http.Response, error) bool { cancel(); return true },
	})
	start := time.Now()
	_, err := client.Get(ctx, "/fixture", nil)
	if !errors.Is(err, context.Canceled) || apierrors.IsRetryable(err) {
		t.Errorf("expected non-retryable cancellation, got %v", err)
	}
	if elapsed := time.Since(start); elapsed >= time.Second {
		t.Errorf("retry backoff ignored cancellation: %v", elapsed)
	}
}
