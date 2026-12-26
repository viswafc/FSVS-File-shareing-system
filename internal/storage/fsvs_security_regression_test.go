package storage

import (
	"bytes"
	"io"
	"testing"

	"github.com/forceu/gokapi/internal/encryption"
	"github.com/forceu/gokapi/internal/helper"
	"github.com/forceu/gokapi/internal/models"
	"github.com/forceu/gokapi/internal/test"
)

func TestFSVSSecurityRegressions(t *testing.T) {
	// 1. Path traversal sanitization in filenames
	sanitized := helper.SanitiseFilename("../../etc/passwd")
	test.IsEqualBool(t, sanitized != "../../etc/passwd", true)

	// 2. SVG files must never be hotlinked (XSS mitigation)
	svg := models.File{
		Name:        "payload.svg",
		ContentType: "image/svg+xml",
	}
	test.IsEqualBool(t, IsAbleHotlink(svg), false)

	// 3. Password-protected images must never be hotlinked
	pwImg := models.File{
		Name:         "secret.png",
		ContentType:  "image/png",
		PasswordHash: "argon2id$salt$hash",
	}
	test.IsEqualBool(t, IsAbleHotlink(pwImg), false)

	// 4. Corrupted / truncated AES-256-GCM ciphertext must fail authentication
	key, err := encryption.GetRandomCipher()
	test.IsNil(t, err)
	wrongKey, err := encryption.GetRandomCipher()
	test.IsNil(t, err)

	plain := []byte("FSVS-security-regression-payload-2026")
	encReader, err := encryption.GetEncryptReader(key, bytes.NewReader(plain))
	test.IsNil(t, err)
	ciphertext, err := io.ReadAll(encReader)
	test.IsNil(t, err)

	// Flip a byte in the ciphertext
	tampered := append([]byte(nil), ciphertext...)
	tampered[len(tampered)-1] ^= 0xFF
	decReader, err := encryption.GetDecryptReader(key, bytes.NewReader(tampered))
	test.IsNil(t, err)
	_, err = io.ReadAll(decReader)
	test.IsNotNil(t, err)

	// Wrong key rejected
	decWrong, err := encryption.GetDecryptReader(wrongKey, bytes.NewReader(ciphertext))
	test.IsNil(t, err)
	_, err = io.ReadAll(decWrong)
	test.IsNotNil(t, err)
}
