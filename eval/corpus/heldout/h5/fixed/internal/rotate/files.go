package rotate

import (
	"compress/gzip"
	"errors"
	"io"
	"io/fs"
	"os"
	"syscall"

	"example.com/logtidy/internal/archive"
)

// moveLog renames the log and leaves an empty one in its place.
func moveLog(path, dest string, info fs.FileInfo) error {
	if err := os.Rename(path, dest); err != nil {
		return err
	}
	f, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o600)
	if errors.Is(err, fs.ErrExist) {
		return nil
	}
	if err != nil {
		return err
	}
	if err := f.Close(); err != nil {
		return err
	}
	return matchAccess(path, info)
}

// copyLog copies the log and empties the original, which stays open in the
// program that writes it.
func copyLog(path, dest string, info fs.FileInfo) error {
	in, err := os.Open(path)
	if err != nil {
		return err
	}
	defer in.Close()
	err = writeNew(dest, info, func(out io.Writer) error {
		_, err := io.Copy(out, in)
		return err
	})
	if err != nil {
		return err
	}
	if err := os.Chtimes(dest, info.ModTime(), info.ModTime()); err != nil {
		os.Remove(dest)
		return err
	}
	return os.Truncate(path, 0)
}

// compress replaces an archive with its gzipped form and returns the new path.
func compress(path string) (string, error) {
	in, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer in.Close()
	info, err := in.Stat()
	if err != nil {
		return "", err
	}
	tmp := path + archive.TempExt
	defer os.Remove(tmp)
	err = writeNew(tmp, info, func(out io.Writer) error {
		zw := gzip.NewWriter(out)
		if _, err := io.Copy(zw, in); err != nil {
			return err
		}
		return zw.Close()
	})
	if err != nil {
		return "", err
	}
	if err := os.Chtimes(tmp, info.ModTime(), info.ModTime()); err != nil {
		return "", err
	}
	dest := path + archive.GzipExt
	if err := os.Rename(tmp, dest); err != nil {
		return "", err
	}
	return dest, os.Remove(path)
}

// writeNew fills a file that gets the owner and permissions in info. Nothing is
// left behind when that fails.
func writeNew(path string, info fs.FileInfo, fill func(io.Writer) error) error {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0o600)
	if err != nil {
		return err
	}
	defer f.Close()
	err = fill(f)
	if err == nil {
		err = matchAccess(path, info)
	}
	if err == nil {
		err = f.Close()
	}
	if err != nil {
		os.Remove(path)
	}
	return err
}

// matchAccess gives a file the owner and permissions of the log. Only root can
// give files away, so for other users the owner stays as it is.
func matchAccess(path string, info fs.FileInfo) error {
	if st, ok := info.Sys().(*syscall.Stat_t); ok {
		err := os.Chown(path, int(st.Uid), int(st.Gid))
		if err != nil && !errors.Is(err, fs.ErrPermission) {
			return err
		}
	}
	return os.Chmod(path, info.Mode().Perm())
}
