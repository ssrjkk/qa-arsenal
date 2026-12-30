package base

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"regexp"
	"strings"
	"time"

	"go-framework-guap/core/errors"
	"go-framework-guap/core/utils"
)

type Config struct {
	BaseURL        string
	Timeout        time.Duration
	MaxRetries     int
	RetryDelay     time.Duration
	RetryCondition func(*http.Response, error) bool
}

type Client struct {
	baseURL string
	client  *http.Client
	config  Config
}

func NewClient(cfg Config) *Client {
	if cfg.Timeout == 0 {
		cfg.Timeout = 30 * time.Second
	}
	if cfg.MaxRetries == 0 {
		cfg.MaxRetries = 3
	}
	if cfg.RetryDelay == 0 {
		cfg.RetryDelay = 500 * time.Millisecond
	}
	if cfg.RetryCondition == nil {
		cfg.RetryCondition = defaultRetryCondition
	}

	return &Client{
		baseURL: cfg.BaseURL,
		client: &http.Client{
			Timeout: cfg.Timeout,
		},
		config: cfg,
	}
}

func defaultRetryCondition(resp *http.Response, err error) bool {
	if err != nil {
		return true
	}
	return resp.StatusCode >= 500 || resp.StatusCode == 429
}

func (c *Client) buildURL(path string, query map[string]string) (string, error) {
	u, err := url.Parse(c.baseURL + path)
	if err != nil {
		return "", fmt.Errorf("invalid request URL: %w", err)
	}
	if len(query) > 0 {
		q := u.Query()
		for k, v := range query {
			q.Add(k, v)
		}
		u.RawQuery = q.Encode()
	}
	return u.String(), nil
}

type RequestOption func(*http.Request)

func WithHeaders(headers map[string]string) RequestOption {
	return func(req *http.Request) {
		for k, v := range headers {
			req.Header.Set(k, v)
		}
	}
}

// encodingErrorBody carries an encoder failure through the existing RequestOption
// signature without changing the public API or sending an empty request.
type encodingErrorBody struct{ err error }

func (b *encodingErrorBody) Read([]byte) (int, error) { return 0, b.err }
func (b *encodingErrorBody) Close() error             { return nil }

func WithBody(body interface{}) RequestOption {
	return func(req *http.Request) {
		if body == nil {
			return
		}
		var buf bytes.Buffer
		if s, ok := body.(string); ok {
			buf.WriteString(s)
			req.Header.Set("Content-Type", "application/json")
		} else {
			if err := json.NewEncoder(&buf).Encode(body); err != nil {
				bodyErr := fmt.Errorf("failed to encode request body: %w", err)
				req.Body = &encodingErrorBody{err: bodyErr}
				req.ContentLength = 0
				req.GetBody = func() (io.ReadCloser, error) { return nil, bodyErr }
				return
			}
			req.Header.Set("Content-Type", "application/json")
		}
		payload := buf.Bytes()
		req.ContentLength = int64(len(payload))
		req.GetBody = func() (io.ReadCloser, error) {
			if len(payload) == 0 {
				return http.NoBody, nil
			}
			return io.NopCloser(bytes.NewReader(payload)), nil
		}
		req.Body, _ = req.GetBody()
	}
}

type Response struct {
	StatusCode int
	Headers    http.Header
	Body       []byte
	Duration   time.Duration
	RequestURL string
}

func waitForRetry(ctx context.Context, delay time.Duration) error {
	timer := time.NewTimer(delay)
	defer timer.Stop()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-timer.C:
		return ctx.Err()
	}
}

func (c *Client) doRequest(ctx context.Context, method, path string, query map[string]string, opts ...RequestOption) (*Response, error) {
	if c.config.MaxRetries < 0 {
		return nil, fmt.Errorf("MaxRetries must not be negative")
	}
	requestURL, err := c.buildURL(path, query)
	if err != nil {
		return nil, err
	}

	req, err := http.NewRequestWithContext(ctx, method, requestURL, nil)
	if err != nil {
		return nil, fmt.Errorf("failed to create request: %w", err)
	}

	for _, opt := range opts {
		opt(req)
	}
	if bodyErr, ok := req.Body.(*encodingErrorBody); ok {
		return nil, bodyErr.err
	}

	headers := make(map[string]string)
	for k := range req.Header {
		headers[k] = req.Header.Get(k)
	}

	reqLog := &utils.RequestLog{
		Method:  method,
		URL:     requestURL,
		Headers: headers,
		Time:    time.Now(),
	}
	utils.LogRequest(reqLog)

	var lastErr error
	for attempt := 0; attempt <= c.config.MaxRetries; attempt++ {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		start := time.Now()

		attemptReq := req
		if attempt > 0 {
			attemptReq = req.Clone(ctx)
			if req.Body != nil && req.Body != http.NoBody {
				if req.GetBody == nil {
					return nil, fmt.Errorf("cannot retry request with a non-replayable body")
				}
				attemptReq.Body, err = req.GetBody()
				if err != nil {
					return nil, fmt.Errorf("failed to recreate request body: %w", err)
				}
			}
		}
		resp, err := c.client.Do(attemptReq)
		if err != nil {
			if ctxErr := ctx.Err(); ctxErr != nil {
				return nil, ctxErr
			}
			lastErr = err
			if attempt < c.config.MaxRetries && c.config.RetryCondition(resp, err) {
				utils.Warn("Request failed (attempt %d/%d): %T", attempt+1, c.config.MaxRetries, err)
				if err := waitForRetry(ctx, c.config.RetryDelay*time.Duration(attempt+1)); err != nil {
					return nil, err
				}
				continue
			}
			return nil, errors.NewRetryableError(err)
		}

		respBody, err := io.ReadAll(resp.Body)
		resp.Body.Close()
		if err != nil {
			lastErr = err
			return nil, fmt.Errorf("failed to read response body: %w", err)
		}

		respHeaders := make(map[string]string)
		for k := range resp.Header {
			respHeaders[k] = resp.Header.Get(k)
		}

		respLog := &utils.ResponseLog{
			StatusCode: resp.StatusCode,
			Headers:    respHeaders,
			Body:       string(respBody),
			Duration:   time.Since(start),
		}

		utils.LogResponse(respLog, requestURL)

		if resp.StatusCode >= 400 && attempt < c.config.MaxRetries && c.config.RetryCondition(resp, nil) {
			utils.Warn("Got %d (attempt %d/%d)", resp.StatusCode, attempt+1, c.config.MaxRetries)
			if err := waitForRetry(ctx, c.config.RetryDelay*time.Duration(attempt+1)); err != nil {
				return nil, err
			}
			continue
		}

		return &Response{
			StatusCode: resp.StatusCode,
			Headers:    resp.Header,
			Body:       respBody,
			Duration:   time.Since(start),
			RequestURL: requestURL,
		}, nil
	}

	return nil, lastErr
}

func (c *Client) Get(ctx context.Context, path string, query map[string]string, opts ...RequestOption) (*Response, error) {
	return c.doRequest(ctx, http.MethodGet, path, query, opts...)
}

func (c *Client) Post(ctx context.Context, path string, body interface{}, opts ...RequestOption) (*Response, error) {
	return c.doRequest(ctx, http.MethodPost, path, nil, append(opts, WithBody(body))...)
}

func (c *Client) Put(ctx context.Context, path string, body interface{}, opts ...RequestOption) (*Response, error) {
	return c.doRequest(ctx, http.MethodPut, path, nil, append(opts, WithBody(body))...)
}

func (c *Client) Patch(ctx context.Context, path string, body interface{}, opts ...RequestOption) (*Response, error) {
	return c.doRequest(ctx, http.MethodPatch, path, nil, append(opts, WithBody(body))...)
}

func (c *Client) Delete(ctx context.Context, path string, opts ...RequestOption) (*Response, error) {
	return c.doRequest(ctx, http.MethodDelete, path, nil, opts...)
}

func (c *Client) DecodeJSON(resp *Response, target interface{}) error {
	return json.Unmarshal(resp.Body, target)
}

var emailRegex = regexp.MustCompile(`^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$`)

func ValidateEmail(email string) bool {
	return emailRegex.MatchString(email)
}

func ValidateRequired(value, fieldName string) error {
	if strings.TrimSpace(value) == "" {
		return errors.NewValidationError(fieldName, "is required")
	}
	return nil
}

func ValidateRange(value, fieldName string, min, max int) error {
	if len(value) < min || len(value) > max {
		return fmt.Errorf("field %s must be between %d and %d characters", fieldName, min, max)
	}
	return nil
}
