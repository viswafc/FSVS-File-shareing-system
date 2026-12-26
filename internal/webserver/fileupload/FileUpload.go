package fileupload

import (
	"errors"
	"io"
	"net/http"
	"strconv"
	"time"

	"github.com/forceu/gokapi/internal/configuration"
	"github.com/forceu/gokapi/internal/configuration/database"
	"github.com/forceu/gokapi/internal/logging"
	"github.com/forceu/gokapi/internal/models"
	"github.com/forceu/gokapi/internal/storage"
	"github.com/forceu/gokapi/internal/storage/chunking"
	"github.com/forceu/gokapi/internal/storage/chunking/chunkreservation"
	"github.com/forceu/gokapi/internal/webserver/errorHandling/errorcodes"
)

const minChunkSize = 5 * 1024 * 1024
const minChunkSizeLowMaxChunk = 1 * 1024 * 1024

// ProcessCompleteFile processes a file upload request
// This is only used when a complete file is uploaded through the API with /files/add
// Normally a file is created from a chunk
func ProcessCompleteFile(w http.ResponseWriter, r *http.Request, userId, maxMemory int) error {
	err := r.ParseMultipartForm(int64(maxMemory) * 1024 * 1024)
	if err != nil {
		return err
	}
	defer r.MultipartForm.RemoveAll()
	config, err := parseConfig(r.Form)
	if err != nil {
		return err
	}
	file, header, err := r.FormFile("file")
	if err != nil {
		return err
	}

	config.FileRequestId = ""
	result, err := storage.NewFile(file, header, userId, config)
	defer file.Close()
	if err != nil {
		return err
	}
	user, _ := database.GetUser(userId)
	logging.LogUpload(result, user, models.FileRequest{})
	_, _ = io.WriteString(w, result.ToJsonResult(config.ExternalUrl, configuration.Get().IncludeFilename))
	return nil
}

func isChunkMinChunkSize(r *http.Request, offset, fileSize int64) bool {
	minReqChunkSize := minChunkSize
	if configuration.Get().ChunkSize < 5 {
		minReqChunkSize = minChunkSizeLowMaxChunk
	}
	if r.ContentLength >= int64(minReqChunkSize) {
		return true
	}
	if r.ContentLength >= (fileSize - offset) {
		return true
	}
	return false
}

// ProcessNewChunk processes a file chunk upload request
func ProcessNewChunk(w http.ResponseWriter, r *http.Request, isApiCall bool, filerequestId string, maxFileSize int64) (int, error) {
	err := r.ParseMultipartForm(int64(configuration.Get().MaxMemory) * 1024 * 1024)
	if err != nil {
		return errorcodes.CannotParse, err
	}
	defer r.MultipartForm.RemoveAll()
	chunkInfo, err := chunking.ParseChunkInfo(r, isApiCall)
	if err != nil {
		return errorcodes.InvalidUserInput, err
	}
	file, header, err := r.FormFile("file")
	if err != nil {
		return errorcodes.InvalidUserInput, err
	}

	if !isChunkMinChunkSize(r, chunkInfo.Offset, chunkInfo.TotalFilesizeBytes) {
		return errorcodes.ChunkTooSmall, storage.ErrorChunkTooSmall
	}
	if chunkInfo.TotalFilesizeBytes > maxFileSize || chunkInfo.Offset > maxFileSize {
		return errorcodes.FileTooLarge, storage.ErrorFileTooLarge
	}

	if filerequestId != "" {
		if !chunkreservation.SetUploading(filerequestId, chunkInfo.UUID) {
			return errorcodes.InvalidChunkReservation, errors.New("chunk reservation has expired or was not requested")
		}
	}

	err = chunking.NewChunk(file, header, chunkInfo, maxFileSize)
	defer file.Close()
	if err != nil {
		return errorcodes.CannotAllocateFile, err
	}
	_, _ = io.WriteString(w, "{\"result\":\"OK\"}")
	return 0, nil
}

// ParseFileHeader parses the parameters for CompleteChunk()
// This is done as two operations, as CompleteChunk can be blocking too long
// for an HTTP request, by calling this function first, r can be closed afterwards
func ParseFileHeader(r *http.Request) (string, chunking.FileHeader, models.UploadParameters, error) {
	err := r.ParseForm()
	if err != nil {
		return "", chunking.FileHeader{}, models.UploadParameters{}, err
	}
	chunkId := r.PostForm.Get("chunkid")
	config, err := parseConfig(r.Form)
	if err != nil {
		return "", chunking.FileHeader{}, models.UploadParameters{}, err
	}
	header, err := chunking.ParseFileHeader(r)
	if err != nil {
		return "", chunking.FileHeader{}, models.UploadParameters{}, err
	}
	return chunkId, header, config, nil
}

// CompleteChunk processes a file after all the chunks have been completed
// The parameters can be generated with  ParseFileHeader()
func CompleteChunk(chunkId string, header chunking.FileHeader, userId int, config models.UploadParameters) (models.File, error) {
	return storage.NewFileFromChunk(chunkId, header, userId, config)
}

const (
	minExpiryDuration = 1 * time.Minute
	maxExpiryDuration = 3650 * 24 * time.Hour // 10 years
)

// ParseExpiryDuration parses a flexible expiration duration string such as
// "5m", "15m", "30m", "1h", "6h", "12h", "24h", "7d", "30d", or any valid Go
// duration string within [1m, 3650d].
func ParseExpiryDuration(raw string) (time.Duration, error) {
	if raw == "" {
		return 0, errors.New("empty expiry duration")
	}
	var dur time.Duration
	var err error
	if len(raw) > 1 && (raw[len(raw)-1] == 'd' || raw[len(raw)-1] == 'D') {
		days, parseErr := strconv.Atoi(raw[:len(raw)-1])
		if parseErr != nil || days <= 0 {
			return 0, errors.New("invalid day duration")
		}
		dur = time.Duration(days) * 24 * time.Hour
	} else {
		dur, err = time.ParseDuration(raw)
		if err != nil {
			return 0, err
		}
	}
	if dur < minExpiryDuration {
		return 0, errors.New("expiry duration must be at least 1 minute")
	}
	if dur > maxExpiryDuration {
		return 0, errors.New("expiry duration exceeds maximum of 3650 days")
	}
	return dur, nil
}

// CreateUploadConfig populates a new models.UploadParameters struct
func CreateUploadConfig(allowedDownloads, expiryDays int, password string, unlimitedTime, unlimitedDownload, isEnd2End bool, realSize int64, fileRequestId string) models.UploadParameters {
	settings := configuration.Get()
	return models.UploadParameters{
		AllowedDownloads:    allowedDownloads,
		Expiry:              expiryDays,
		ExpiryTimestamp:     time.Now().UTC().Add(time.Duration(expiryDays) * time.Hour * 24).Unix(),
		Password:            password,
		ExternalUrl:         settings.ServerUrl,
		MaxMemory:           settings.MaxMemory,
		UnlimitedTime:       unlimitedTime,
		UnlimitedDownload:   unlimitedDownload,
		IsEndToEndEncrypted: isEnd2End,
		RealSize:            realSize,
		FileRequestId:       fileRequestId,
	}
}

func parseConfig(values formOrHeader) (models.UploadParameters, error) {
	fileRequestId := values.Get("fileRequestId")
	if fileRequestId != "" {
		return CreateUploadConfig(0, 0, "",
			true, true, false, 0, fileRequestId), nil
	}
	allowedDownloads := values.Get("allowedDownloads")
	expiryDays := values.Get("expiryDays")
	expiryDurationRaw := values.Get("expiryDuration")
	expirySecondsRaw := values.Get("expirySeconds")
	password := values.Get("password")
	allowedDownloadsInt, err := strconv.Atoi(allowedDownloads)
	if err != nil {
		allowedDownloadsInt = 1
	}
	expiryDaysInt, err := strconv.Atoi(expiryDays)
	if err != nil {
		expiryDaysInt = 14
	}

	unlimitedDownload := values.Get("isUnlimitedDownload") == "true"
	unlimitedTime := values.Get("isUnlimitedTime") == "true"

	if allowedDownloadsInt == 0 {
		unlimitedDownload = true
	}
	if expiryDaysInt == 0 && expiryDurationRaw == "" && expirySecondsRaw == "" {
		unlimitedTime = true
	}

	var customExpiryDur time.Duration
	hasCustomExpiry := false
	if !unlimitedTime && expiryDurationRaw != "" {
		customExpiryDur, err = ParseExpiryDuration(expiryDurationRaw)
		if err != nil {
			return models.UploadParameters{}, err
		}
		hasCustomExpiry = true
	} else if !unlimitedTime && expirySecondsRaw != "" {
		secs, parseErr := strconv.ParseInt(expirySecondsRaw, 10, 64)
		if parseErr != nil {
			return models.UploadParameters{}, errors.New("invalid expirySeconds value")
		}
		customExpiryDur = time.Duration(secs) * time.Second
		if customExpiryDur < minExpiryDuration {
			return models.UploadParameters{}, errors.New("expiry duration must be at least 1 minute")
		}
		if customExpiryDur > maxExpiryDuration {
			return models.UploadParameters{}, errors.New("expiry duration exceeds maximum of 3650 days")
		}
		hasCustomExpiry = true
	}

	var isEnd2End bool
	var realSize int64
	if values.Get("isE2E") == "true" {
		isEnd2End = true
		realSizeStr := values.Get("realSize")
		realSize, err = strconv.ParseInt(realSizeStr, 10, 64)
		if err != nil {
			return models.UploadParameters{}, err
		}
	}
	cfg := CreateUploadConfig(allowedDownloadsInt, expiryDaysInt, password, unlimitedTime, unlimitedDownload, isEnd2End, realSize, "")
	if hasCustomExpiry {
		cfg.ExpiryTimestamp = time.Now().UTC().Add(customExpiryDur).Unix()
	}
	return cfg, nil
}

type formOrHeader interface {
	Get(key string) string
}
