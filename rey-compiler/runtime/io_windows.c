#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "rey_rt.h"

void rey_eprint(const char* s) {
    if (!s) return;
    fwrite(s, 1, (size_t)rey_str_len(s), stderr);
    fflush(stderr);
}

void rey_eprintln(const char* s) {
    rey_eprint(s);
    fputc('\n', stderr);
    fflush(stderr);
}

static int rey_windows_path_marker(const char* path, const char* marker, size_t marker_length, int64_t* path_length) {
    if (!path) return 0;
    int64_t length = rey_str_len(path);
    if (length < 0 || (uint64_t)length < marker_length || memcmp(path, marker, marker_length) != 0) return 0;
    if (path_length) *path_length = length;
    return 1;
}

static char* rey_windows_copy_path_slice(const char* path, int64_t start, int64_t length) {
    if (!path || start < 0 || length <= 0 || start > rey_str_len(path) - length || memchr(path + start, 0, (size_t)length)) return NULL;
    char* copy = (char*)malloc((size_t)length + 1);
    if (!copy) return NULL;
    memcpy(copy, path + start, (size_t)length);
    copy[length] = '\0';
    return copy;
}

static HANDLE rey_windows_open_marker_file(const char* path, int64_t start, int64_t length) {
    char* file_path = rey_windows_copy_path_slice(path, start, length);
    if (!file_path) rey_runtime_error("readFile: invalid marker path");
    HANDLE file = CreateFileA(file_path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                              NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    free(file_path);
    if (file == INVALID_HANDLE_VALUE) rey_runtime_error("readFile: cannot open");
    return file;
}

static char* rey_windows_read_marker_size(const char* path, int64_t path_length, size_t marker_length) {
    HANDLE file = rey_windows_open_marker_file(path, (int64_t)marker_length, path_length - (int64_t)marker_length);
    LARGE_INTEGER size;
    LARGE_INTEGER zero = {0};
    if (!SetFilePointerEx(file, zero, &size, FILE_END) || size.QuadPart < 0) { CloseHandle(file); rey_runtime_error("readFile: failed to seek for file size"); }
    CloseHandle(file);
    char decimal[32];
    int count = snprintf(decimal, sizeof(decimal), "%lld", (long long)size.QuadPart);
    if (count <= 0 || (size_t)count >= sizeof(decimal)) rey_runtime_error("readFile: failed to format file size");
    return rey_str_new(decimal, count);
}

static char* rey_windows_read_marker_prefix(const char* path, int64_t path_length, size_t marker_length) {
    int64_t index = (int64_t)marker_length;
    int64_t limit = 0;
    int digits = 0;
    while (index < path_length && path[index] != 0) {
        int digit = (unsigned char)path[index] - '0';
        if (digit < 0 || digit > 9 || limit > (65536 - digit) / 10) rey_runtime_error("readFile: invalid file-prefix marker limit");
        limit = limit * 10 + digit;
        digits++;
        index++;
    }
    if (digits == 0 || index >= path_length || path[index] != 0 || limit <= 0 || index + 1 >= path_length)
        rey_runtime_error("readFile: invalid file-prefix marker");
    HANDLE file = rey_windows_open_marker_file(path, index + 1, path_length - index - 1);
    LARGE_INTEGER size;
    LARGE_INTEGER zero = {0};
    if (!SetFilePointerEx(file, zero, &size, FILE_END) || size.QuadPart < 0
        || !SetFilePointerEx(file, zero, NULL, FILE_BEGIN)) { CloseHandle(file); rey_runtime_error("readFile: failed to seek for prefix"); }
    LONGLONG count64 = size.QuadPart < limit ? size.QuadPart : limit;
    size_t count = (size_t)count64;
    char* buffer = (char*)malloc(count ? count : 1);
    if (!buffer) { CloseHandle(file); rey_runtime_error("out of memory"); }
    size_t offset = 0;
    while (offset < count) {
        DWORD chunk = (DWORD)((count - offset) > 65536 ? 65536 : count - offset);
        DWORD received = 0;
        if (!ReadFile(file, buffer + offset, chunk, &received, NULL) || received == 0) {
            free(buffer); CloseHandle(file); rey_runtime_error("readFile: failed to read prefix");
        }
        offset += received;
    }
    CloseHandle(file);
    char* result = rey_str_new(buffer, (int64_t)count);
    free(buffer);
    return result;
}

static void rey_windows_write_cache_atomically(const char* marker_path, const char* content,
                                                int64_t marker_path_length, size_t marker_length) {
    char* path = rey_windows_copy_path_slice(marker_path, (int64_t)marker_length,
                                             marker_path_length - (int64_t)marker_length);
    if (!path) rey_panic_cstr("writeFile: invalid cache publication path");
    size_t path_length = strlen(path);
    if (path_length > SIZE_MAX - 96) { free(path); rey_panic_cstr("writeFile: cache publication path is too long"); }
    char* temporary = (char*)malloc(path_length + 96);
    if (!temporary) { free(path); rey_panic_cstr("out of memory"); }
    static volatile LONG serial = 0;
    HANDLE file = INVALID_HANDLE_VALUE;
    int attempts = 0;
    while (attempts < 32 && file == INVALID_HANDLE_VALUE) {
        LONG value = InterlockedIncrement(&serial);
        int name_length = snprintf(temporary, path_length + 96, "%s.rey-cache-%lu-%lu-%ld.tmp", path,
                                    (unsigned long)GetCurrentProcessId(), (unsigned long)GetCurrentThreadId(), (long)value);
        if (name_length <= 0 || (size_t)name_length >= path_length + 96) break;
        file = CreateFileA(temporary, GENERIC_WRITE, 0, NULL, CREATE_NEW,
                           FILE_ATTRIBUTE_TEMPORARY | FILE_FLAG_WRITE_THROUGH, NULL);
        if (file == INVALID_HANDLE_VALUE && GetLastError() != ERROR_FILE_EXISTS && GetLastError() != ERROR_ALREADY_EXISTS) break;
        attempts++;
    }
    if (file == INVALID_HANDLE_VALUE) { free(temporary); free(path); rey_panic_cstr("writeFile: cannot create cache staging file"); }
    size_t length = (size_t)rey_str_len(content), offset = 0;
    while (offset < length) {
        DWORD chunk = (DWORD)((length - offset) > 1048576 ? 1048576 : length - offset);
        DWORD written = 0;
        if (!WriteFile(file, content + offset, chunk, &written, NULL) || written == 0) {
            CloseHandle(file); DeleteFileA(temporary); free(temporary); free(path);
            rey_panic_cstr("writeFile: failed to stage cache record");
        }
        offset += written;
    }
    BOOL flushed = FlushFileBuffers(file);
    BOOL closed = CloseHandle(file);
    if (!flushed || !closed) {
        DeleteFileA(temporary); free(temporary); free(path); rey_panic_cstr("writeFile: failed to flush cache record");
    }
    if (!MoveFileExA(temporary, path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        DeleteFileA(temporary); free(temporary); free(path); rey_panic_cstr("writeFile: failed to publish cache record");
    }
    free(temporary);
    free(path);
}

char* rey_read_file(const char* path) {
    if (!path) rey_runtime_error("readFile: cannot open");
    static const char size_marker[] = "\0rey-file-size-v1\0";
    static const char prefix_marker[] = "\0rey-file-prefix-v1\0";
    int64_t marker_path_length = 0;
    if (rey_windows_path_marker(path, size_marker, sizeof(size_marker) - 1, &marker_path_length))
        return rey_windows_read_marker_size(path, marker_path_length, sizeof(size_marker) - 1);
    if (rey_windows_path_marker(path, prefix_marker, sizeof(prefix_marker) - 1, &marker_path_length))
        return rey_windows_read_marker_prefix(path, marker_path_length, sizeof(prefix_marker) - 1);
    DWORD attributes = GetFileAttributesA(path);
    if (attributes == INVALID_FILE_ATTRIBUTES || (attributes & FILE_ATTRIBUTE_DIRECTORY))
        rey_runtime_error("readFile: cannot open");
    HANDLE file = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                              FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) rey_runtime_error("readFile: cannot open");
    LARGE_INTEGER size;
    if (!GetFileSizeEx(file, &size) || size.QuadPart < 0 || size.QuadPart > INT64_MAX - 1) {
        CloseHandle(file);
        rey_panic_cstr("readFile: failed to read length");
    }
    size_t length = (size_t)size.QuadPart;
    char* buffer = (char*)malloc(length ? length : 1);
    if (!buffer) {
        CloseHandle(file);
        rey_panic_cstr("out of memory");
    }
    size_t offset = 0;
    while (offset < length) {
        DWORD chunk = (DWORD)((length - offset) > 1048576 ? 1048576 : length - offset);
        DWORD received = 0;
        if (!ReadFile(file, buffer + offset, chunk, &received, NULL) || received == 0) {
            free(buffer);
            CloseHandle(file);
            rey_runtime_error("readFile: cannot open");
        }
        offset += received;
    }
    CloseHandle(file);
    char* result = rey_str_new(buffer, (int64_t)length);
    free(buffer);
    return result;
}

void rey_write_file(const char* path, const char* content) {
    if (!path || !content) rey_panic_cstr("writeFile: cannot open for writing");
    static const char publish_marker[] = "\0rey-cache-publish-v1\0";
    int64_t marker_path_length = 0;
    if (rey_windows_path_marker(path, publish_marker, sizeof(publish_marker) - 1, &marker_path_length)) {
        rey_windows_write_cache_atomically(path, content, marker_path_length, sizeof(publish_marker) - 1);
        return;
    }
    HANDLE file = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS,
                              FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) rey_panic_cstr("writeFile: cannot open for writing");
    size_t length = (size_t)rey_str_len(content), offset = 0;
    while (offset < length) {
        DWORD chunk = (DWORD)((length - offset) > 1048576 ? 1048576 : length - offset);
        DWORD written = 0;
        if (!WriteFile(file, content + offset, chunk, &written, NULL) || written == 0) {
            CloseHandle(file);
            rey_panic_cstr("writeFile: failed to write");
        }
        offset += written;
    }
    if (!CloseHandle(file)) rey_panic_cstr("writeFile: failed to write");
}

void rey_append_file(const char* path, const char* content) {
    if (!path || !content) rey_panic_cstr("appendFile: cannot open");
    HANDLE file = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS,
                              FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) rey_panic_cstr("appendFile: cannot open");
    size_t length = (size_t)rey_str_len(content), offset = 0;
    while (offset < length) {
        DWORD chunk = (DWORD)((length - offset) > 1048576 ? 1048576 : length - offset);
        DWORD written = 0;
        if (!WriteFile(file, content + offset, chunk, &written, NULL) || written == 0) {
            CloseHandle(file);
            rey_panic_cstr("appendFile: failed to write");
        }
        offset += written;
    }
    CloseHandle(file);
}

int64_t rey_file_exists(const char* path) {
    return path && GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES ? 1 : 0;
}

void rey_delete_file(const char* path) {
    if (path) DeleteFileA(path);
}

void rey_mkdir(const char* path) {
    if (path) CreateDirectoryA(path, NULL);
}

int64_t rey_list_dir(const char* path) {
    int64_t result = rey_vec_new();
    if (!path) return result;
    size_t length = strlen(path);
    char* pattern = (char*)malloc(length + 3);
    if (!pattern) return result;
    memcpy(pattern, path, length);
    if (length && path[length - 1] != '\\' && path[length - 1] != '/') pattern[length++] = '\\';
    pattern[length++] = '*';
    pattern[length] = '\0';
    WIN32_FIND_DATAA entry;
    HANDLE search = FindFirstFileA(pattern, &entry);
    free(pattern);
    if (search == INVALID_HANDLE_VALUE) return result;
    do {
        if (strcmp(entry.cFileName, ".") == 0 || strcmp(entry.cFileName, "..") == 0) continue;
        rey_vec_push(result, (int64_t)(uintptr_t)rey_str_cstr(entry.cFileName));
    } while (FindNextFileA(search, &entry));
    FindClose(search);
    return result;
}

static int g_argc = 0;
static char** g_argv = NULL;

void rey_init(int argc, char** argv) {
    g_argc = argc;
    g_argv = argv;
}

static char* rey_windows_exe_path(const char* fallback) {
    DWORD capacity = 512;
    for (;;) {
        char* buffer = (char*)malloc(capacity);
        if (!buffer) return rey_str_cstr(fallback ? fallback : "rey.exe");
        DWORD length = GetModuleFileNameA(NULL, buffer, capacity);
        if (length == 0) {
            free(buffer);
            return rey_str_cstr(fallback ? fallback : "rey.exe");
        }
        if (length < capacity - 1) {
            buffer[length] = '\0';
            char* result = rey_str_cstr(buffer);
            free(buffer);
            return result;
        }
        free(buffer);
        if (capacity >= 32768) return rey_str_cstr(fallback ? fallback : "rey.exe");
        capacity *= 2;
    }
}

int64_t rey_args(void) {
    int64_t result = rey_vec_new();
    for (int i = 0; i < g_argc; i++) {
        const char* value = g_argv[i] ? g_argv[i] : "";
        char* item = i == 0 ? rey_windows_exe_path(value) : rey_str_cstr(value);
        rey_vec_push(result, (int64_t)(uintptr_t)item);
    }
    return result;
}

typedef struct {
    unsigned char* data;
    size_t len;
    size_t cap;
} ReyWindowsBuffer;

static int rey_windows_append(ReyWindowsBuffer* buffer, const void* data, size_t length) {
    if (length > SIZE_MAX - buffer->len - 1) return 0;
    size_t needed = buffer->len + length + 1;
    if (needed > buffer->cap) {
        size_t capacity = buffer->cap ? buffer->cap : 8192;
        while (capacity < needed) {
            if (capacity > SIZE_MAX / 2) { capacity = needed; break; }
            capacity *= 2;
        }
        unsigned char* grown = (unsigned char*)realloc(buffer->data, capacity);
        if (!grown) return 0;
        buffer->data = grown;
        buffer->cap = capacity;
    }
    if (length) memcpy(buffer->data + buffer->len, data, length);
    buffer->len += length;
    buffer->data[buffer->len] = '\0';
    return 1;
}

static int64_t rey_windows_exec_error(const char* operation, DWORD code) {
    char message[256];
    snprintf(message, sizeof(message), "exec failed: %s (Windows error %lu)", operation, (unsigned long)code);
    return rey_err_str(rey_str_cstr(message));
}

int64_t rey_exec_cmd(const char* cmd) {
    if (!cmd) return rey_err_str(rey_str_cstr("exec failed: null command"));
    const char* shell = getenv("COMSPEC");
    if (!shell || !*shell) shell = "C:\\Windows\\System32\\cmd.exe";
    size_t shell_length = strlen(shell), command_length = strlen(cmd);
    if (shell_length > SIZE_MAX - command_length - 16 || shell_length + command_length + 16 > 32760)
        return rey_err_str(rey_str_cstr("exec failed: command is too long"));
    size_t command_line_size = shell_length + command_length + 16;
    char* command_line = (char*)malloc(command_line_size);
    if (!command_line) return rey_err_str(rey_str_cstr("exec failed: out of memory"));
    snprintf(command_line, command_line_size, "\"%s\" /D /C %s", shell, cmd);

    SECURITY_ATTRIBUTES security = {0};
    security.nLength = sizeof(security);
    security.bInheritHandle = TRUE;
    HANDLE read_pipe = NULL, write_pipe = NULL;
    if (!CreatePipe(&read_pipe, &write_pipe, &security, 0)) {
        DWORD error = GetLastError();
        free(command_line);
        return rey_windows_exec_error("CreatePipe", error);
    }
    SetHandleInformation(read_pipe, HANDLE_FLAG_INHERIT, 0);
    STARTUPINFOA startup = {0};
    startup.cb = sizeof(startup);
    startup.dwFlags = STARTF_USESTDHANDLES;
    startup.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    startup.hStdOutput = write_pipe;
    startup.hStdError = write_pipe;
    PROCESS_INFORMATION process = {0};
    BOOL started = CreateProcessA(shell, command_line, NULL, NULL, TRUE, CREATE_NO_WINDOW,
                                  NULL, NULL, &startup, &process);
    DWORD start_error = started ? ERROR_SUCCESS : GetLastError();
    free(command_line);
    CloseHandle(write_pipe);
    if (!started) {
        CloseHandle(read_pipe);
        return rey_windows_exec_error("CreateProcess", start_error);
    }

    ReyWindowsBuffer output = {0};
    unsigned char chunk[8192];
    int capture_failed = 0;
    for (;;) {
        DWORD received = 0;
        if (!ReadFile(read_pipe, chunk, sizeof(chunk), &received, NULL)) {
            if (GetLastError() == ERROR_BROKEN_PIPE) break;
            capture_failed = 1;
            break;
        }
        if (received == 0) break;
        if (!capture_failed && !rey_windows_append(&output, chunk, received)) capture_failed = 1;
    }
    CloseHandle(read_pipe);
    WaitForSingleObject(process.hProcess, INFINITE);
    DWORD exit_code = 1;
    GetExitCodeProcess(process.hProcess, &exit_code);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    if (capture_failed) {
        free(output.data);
        return rey_err_str(rey_str_cstr("exec failed: could not capture child output"));
    }
    if (exit_code == 0) {
        char* result = output.data ? rey_str_cstr((const char*)output.data) : rey_str_empty();
        free(output.data);
        return rey_ok_str(result);
    }

    char status[96];
    snprintf(status, sizeof(status), "command failed (exit code %lu)\noutput:\n", (unsigned long)exit_code);
    ReyWindowsBuffer message = {0};
    int ok = rey_windows_append(&message, status, strlen(status)) &&
             rey_windows_append(&message, output.data ? output.data : (const unsigned char*)"", output.len);
    free(output.data);
    if (!ok) {
        free(message.data);
        return rey_err_str(rey_str_cstr("exec failed: out of memory formatting command error"));
    }
    int64_t result = rey_err_str(rey_str_cstr((const char*)message.data));
    free(message.data);
    return result;
}

void rey_exit(int64_t code) { ExitProcess((UINT)code); }

char* rey_get_env(const char* name) {
    const char* value = name ? getenv(name) : NULL;
    return value ? rey_str_cstr(value) : rey_str_empty();
}

REY_NORETURN void rey_panic_cstr(const char* message) {
    fprintf(stderr, "rey panic: %s\n", message ? message : "(null)");
    ExitProcess(1);
}

REY_NORETURN void rey_runtime_error(const char* message) {
    fprintf(stderr, "error: %s\n", message ? message : "(null)");
    ExitProcess(1);
}
