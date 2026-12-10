#ifndef _WIN32
#define _POSIX_C_SOURCE 200809L
#endif
#include "abfp_transport.h"
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0601
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <process.h>
#else
#include <arpa/inet.h>
#include <pthread.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>
#endif

#define ABFP_QUEUE_CAPACITY 64
#define ABFP_LINE_CAPACITY 128

#ifdef _WIN32
typedef SOCKET abfp_socket_t;
typedef int abfp_io_ssize_t;
#define ABFP_INVALID_SOCKET INVALID_SOCKET
static INIT_ONCE sync_init_once = INIT_ONCE_STATIC_INIT;
static CRITICAL_SECTION mutex;
static CRITICAL_SECTION send_mutex;
static CONDITION_VARIABLE ready;
static HANDLE worker = NULL;
static bool wsa_initialized;

static BOOL CALLBACK abfp_sync_init_cb(PINIT_ONCE once, PVOID param, PVOID *ctx)
{
    (void)once;
    (void)param;
    (void)ctx;
    InitializeCriticalSection(&mutex);
    InitializeCriticalSection(&send_mutex);
    InitializeConditionVariable(&ready);
    return TRUE;
}

static void abfp_sync_ensure_init(void)
{
    (void)InitOnceExecuteOnce(&sync_init_once, abfp_sync_init_cb, NULL, NULL);
}

static void abfp_lock(CRITICAL_SECTION *cs) { EnterCriticalSection(cs); }
static void abfp_unlock(CRITICAL_SECTION *cs) { LeaveCriticalSection(cs); }
static void abfp_cond_signal(void) { WakeConditionVariable(&ready); }
static void abfp_cond_broadcast(void) { WakeAllConditionVariable(&ready); }
static void abfp_cond_wait(void) { (void)SleepConditionVariableCS(&ready, &mutex, INFINITE); }
static bool abfp_socket_valid(abfp_socket_t s) { return s != INVALID_SOCKET; }
static void abfp_socket_close(abfp_socket_t s) { closesocket(s); }
static void abfp_socket_shutdown(abfp_socket_t s) { shutdown(s, SD_BOTH); }
static bool abfp_socket_interrupted(void) { return WSAGetLastError() == WSAEINTR; }
#else
typedef int abfp_socket_t;
typedef ssize_t abfp_io_ssize_t;
#define ABFP_INVALID_SOCKET (-1)
static pthread_mutex_t mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t send_mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t ready = PTHREAD_COND_INITIALIZER;
static pthread_t worker;

static void abfp_sync_ensure_init(void) {}
static void abfp_lock(pthread_mutex_t *m) { pthread_mutex_lock(m); }
static void abfp_unlock(pthread_mutex_t *m) { pthread_mutex_unlock(m); }
static void abfp_cond_signal(void) { pthread_cond_signal(&ready); }
static void abfp_cond_broadcast(void) { pthread_cond_broadcast(&ready); }
static void abfp_cond_wait(void) { pthread_cond_wait(&ready, &mutex); }
static bool abfp_socket_valid(abfp_socket_t s) { return s >= 0; }
static void abfp_socket_close(abfp_socket_t s) { close(s); }
static void abfp_socket_shutdown(abfp_socket_t s) { shutdown(s, SHUT_RDWR); }
static bool abfp_socket_interrupted(void) { return errno == EINTR; }
#endif

static abfp_command queue[ABFP_QUEUE_CAPACITY];
static size_t head, count;
static abfp_socket_t listen_fd = ABFP_INVALID_SOCKET;
static abfp_socket_t active_fd = ABFP_INVALID_SOCKET;
static bool running, worker_started;

bool abfp_transport_parse_command_ex(const char *line, abfp_command *out)
{
    static const struct { const char *name; abfp_command_type command; } simple_names[] = {
        {"WAIT", ABFP_COMMAND_WAIT},
        {"REST", ABFP_COMMAND_REST},
        {"AUTOPICKUP", ABFP_COMMAND_AUTOPICKUP},
        {"GO_UP", ABFP_COMMAND_GO_UP},
        {"GO_DOWN", ABFP_COMMAND_GO_DOWN},
        {"MOVE_NORTH", ABFP_COMMAND_MOVE_NORTH},
        {"MOVE_SOUTH", ABFP_COMMAND_MOVE_SOUTH},
        {"MOVE_WEST", ABFP_COMMAND_MOVE_WEST},
        {"MOVE_EAST", ABFP_COMMAND_MOVE_EAST},
        {"MOVE_NORTH_WEST", ABFP_COMMAND_MOVE_NORTH_WEST},
        {"MOVE_NORTH_EAST", ABFP_COMMAND_MOVE_NORTH_EAST},
        {"MOVE_SOUTH_WEST", ABFP_COMMAND_MOVE_SOUTH_WEST},
        {"MOVE_SOUTH_EAST", ABFP_COMMAND_MOVE_SOUTH_EAST},
        {"ALTER_NORTH", ABFP_COMMAND_ALTER_NORTH},
        {"ALTER_SOUTH", ABFP_COMMAND_ALTER_SOUTH},
        {"ALTER_WEST", ABFP_COMMAND_ALTER_WEST},
        {"ALTER_EAST", ABFP_COMMAND_ALTER_EAST},
        {"ALTER_NORTH_WEST", ABFP_COMMAND_ALTER_NORTH_WEST},
        {"ALTER_NORTH_EAST", ABFP_COMMAND_ALTER_NORTH_EAST},
        {"ALTER_SOUTH_WEST", ABFP_COMMAND_ALTER_SOUTH_WEST},
        {"ALTER_SOUTH_EAST", ABFP_COMMAND_ALTER_SOUTH_EAST},
        {"NEW_CHAR", ABFP_COMMAND_NEW_CHAR},
        {"SAVE", ABFP_COMMAND_SAVE_GAME},
        {"BIRTH_ROLL", ABFP_COMMAND_BIRTH_ROLL},
        {"BIRTH_RESET", ABFP_COMMAND_BIRTH_RESET_STATS},
        {"BIRTH_ACCEPT", ABFP_COMMAND_BIRTH_ACCEPT},
        {"WIZ_ADVANCE", ABFP_COMMAND_WIZ_ADVANCE},
        {"WIZ_CURE", ABFP_COMMAND_WIZ_CURE}
    };
    static const struct { const char *prefix; abfp_command_type command; bool allow_neg_first; } param_names[] = {
        {"USE ", ABFP_COMMAND_USE_ITEM, false},
        {"QUAFF ", ABFP_COMMAND_QUAFF_ITEM, false},
        {"READ ", ABFP_COMMAND_READ_ITEM, false},
        {"EAT ", ABFP_COMMAND_EAT_ITEM, false},
        {"WIELD ", ABFP_COMMAND_WIELD_ITEM, false},
        {"TAKEOFF ", ABFP_COMMAND_TAKEOFF_ITEM, false},
        {"DROP ", ABFP_COMMAND_DROP_ITEM, false},
        {"REFILL ", ABFP_COMMAND_REFILL_ITEM, false},
        {"BUY ", ABFP_COMMAND_SHOP_BUY, false},
        {"SELL ", ABFP_COMMAND_SHOP_SELL, false},
        {"FIRE ", ABFP_COMMAND_FIRE_ITEM, true},
        {"THROW ", ABFP_COMMAND_THROW_ITEM, false},
        {"CAST ", ABFP_COMMAND_CAST_SPELL, false},
        {"STUDY ", ABFP_COMMAND_STUDY_SPELL, false},
        {"BIRTH_RACE ", ABFP_COMMAND_BIRTH_RACE, false},
        {"BIRTH_CLASS ", ABFP_COMMAND_BIRTH_CLASS, false},
        {"BIRTH_BUY ", ABFP_COMMAND_BIRTH_BUY_STAT, false},
        {"BIRTH_SELL ", ABFP_COMMAND_BIRTH_SELL_STAT, false},
        {"BIRTH_RESET ", ABFP_COMMAND_BIRTH_RESET_STATS, false},
        {"BIRTH_NO_SELLING ", ABFP_COMMAND_BIRTH_NO_SELLING, false},
        {"INSPECT ", ABFP_COMMAND_INSPECT_MONSTER, false},
        {"WIZ_JUMP ", ABFP_COMMAND_WIZ_JUMP, false}
    };
    static const struct { const char *prefix; abfp_command_type command; } text_names[] = {
        {"BIRTH_NAME ", ABFP_COMMAND_BIRTH_NAME},
        {"BIRTH_ACCEPT ", ABFP_COMMAND_BIRTH_ACCEPT},
        {"SAVE ", ABFP_COMMAND_SAVE_GAME},
        {"LOAD ", ABFP_COMMAND_LOAD_GAME},
        {"DELETE_SAVE ", ABFP_COMMAND_DELETE_SAVE}
    };
    size_t i, length;
    if (!line || !out) return false;
    length = strcspn(line, "\r\n");
    for (i = 0; i < sizeof(simple_names) / sizeof(simple_names[0]); ++i) {
        if (strlen(simple_names[i].name) == length &&
            memcmp(line, simple_names[i].name, length) == 0) {
            if (simple_names[i].command == ABFP_COMMAND_WIZ_ADVANCE ||
                simple_names[i].command == ABFP_COMMAND_WIZ_CURE) {
                const char *aud = getenv("ABFP_ENABLE_WIZARD_AUDIT");
                if (!aud || strcmp(aud, "1") != 0) return false;
            }
            memset(out, 0, sizeof(*out));
            out->type = simple_names[i].command;
            out->arg1 = (simple_names[i].command == ABFP_COMMAND_BIRTH_RESET_STATS) ? 1 : 0;
            out->arg2 = 1;
            return true;
        }
    }
    for (i = 0; i < sizeof(text_names) / sizeof(text_names[0]); ++i) {
        size_t plen = strlen(text_names[i].prefix);
        if (length > plen && memcmp(line, text_names[i].prefix, plen) == 0) {
            size_t j, out_len = 0;
            memset(out, 0, sizeof(*out));
            out->type = text_names[i].command;
            for (j = plen; j < length && out_len + 1 < sizeof(out->text) && out_len < 31; ++j) {
                unsigned char ch = (unsigned char)line[j];
                if (isalnum(ch) || ch == ' ' || ch == '-' || ch == '_' || ch == '\'') {
                    out->text[out_len++] = (char)ch;
                }
            }
            out->text[out_len] = '\0';
            return out_len > 0 || text_names[i].command == ABFP_COMMAND_BIRTH_ACCEPT;
        }
    }
    for (i = 0; i < sizeof(param_names) / sizeof(param_names[0]); ++i) {
        size_t plen = strlen(param_names[i].prefix);
        if (length > plen && memcmp(line, param_names[i].prefix, plen) == 0) {
            char buf[ABFP_LINE_CAPACITY];
            char *p = buf, *end = NULL;
            long vals[4] = { 0, 1, 0, 0 };
            int nvals = 0;
            long min_first = param_names[i].allow_neg_first ? -1 : 0;
            if (length - plen >= sizeof(buf)) return false;
            memcpy(buf, line + plen, length - plen);
            buf[length - plen] = '\0';
            while (*p && nvals < 4) {
                long v;
                while (*p == ' ') ++p;
                if (!*p) break;
                v = strtol(p, &end, 10);
                if (end == p) return false;
                if (nvals == 0) {
                    if (v < min_first || v > 4096) return false;
                } else {
                    if (v < 0 || v > 999) return false;
                }
                vals[nvals++] = v;
                p = end;
            }
            while (*p == ' ') ++p;
            if (nvals < 1 || *p != '\0') return false;
            if (param_names[i].command == ABFP_COMMAND_WIZ_JUMP) {
                const char *aud = getenv("ABFP_ENABLE_WIZARD_AUDIT");
                if (!aud || strcmp(aud, "1") != 0) return false;
                if (vals[0] < 0 || vals[0] > 100) return false;
            }
            memset(out, 0, sizeof(*out));
            out->type = param_names[i].command;
            out->arg1 = (int32_t)vals[0];
            out->arg2 = (int32_t)vals[1];
            out->arg3 = (int32_t)vals[2];
            out->arg4 = (int32_t)vals[3];
            return true;
        }
    }
    return false;
}

bool abfp_transport_parse_command(const char *line, abfp_command_type *out)
{
    abfp_command cmd;
    if (!out || !abfp_transport_parse_command_ex(line, &cmd)) return false;
    *out = cmd.type;
    return true;
}

static bool enqueue(const abfp_command *command)
{
    bool accepted = false;
    abfp_lock(&mutex);
    if (running && count < ABFP_QUEUE_CAPACITY) {
        queue[(head + count) % ABFP_QUEUE_CAPACITY] = *command;
        ++count; accepted = true; abfp_cond_signal();
    }
    abfp_unlock(&mutex);
    return accepted;
}
static void serve_client(abfp_socket_t fd)
{
    char line[ABFP_LINE_CAPACITY], buffer[128];
    size_t used = 0;
    bool discarding = false;
    abfp_io_ssize_t n;
    while (1) {
        abfp_io_ssize_t i;
#ifdef _WIN32
        n = recv(fd, buffer, (int)sizeof(buffer), 0);
#else
        n = recv(fd, buffer, sizeof(buffer), 0);
#endif
        if (n < 0 && abfp_socket_interrupted()) continue;
        if (n <= 0) break;
        for (i = 0; i < n; ++i) {
            char ch = buffer[i];
            if (ch == '\n') {
                abfp_command command;
                if (!discarding) {
                    line[used] = '\0';
                    if (abfp_transport_parse_command_ex(line, &command)) (void)enqueue(&command);
                }
                used = 0;
                discarding = false;
            } else if (ch != '\r' && !discarding) {
                if (used + 1 < sizeof(line)) line[used++] = ch;
                else { used = 0; discarding = true; }
            }
        }
        abfp_lock(&mutex);
        if (!running) { abfp_unlock(&mutex); break; }
        abfp_unlock(&mutex);
    }
}
#ifdef _WIN32
static unsigned __stdcall worker_main(void *unused)
#else
static void *worker_main(void *unused)
#endif
{
    (void)unused;
    while (1) {
        abfp_socket_t server_fd, fd;
        bool serve, keep_running;
        abfp_lock(&mutex);
        server_fd = listen_fd;
        keep_running = running;
        abfp_unlock(&mutex);
        if (!keep_running || !abfp_socket_valid(server_fd)) break;
        fd = accept(server_fd, NULL, NULL);
        if (!abfp_socket_valid(fd)) {
            if (abfp_socket_interrupted()) continue;
            break;
        }
        abfp_lock(&mutex);
        active_fd = fd;
        serve = running;
        if (!serve) abfp_socket_shutdown(fd);
        abfp_cond_broadcast();
        abfp_unlock(&mutex);
#ifdef _WIN32
        {
            DWORD timeout_ms = 200;
            (void)setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO,
                (const char *)&timeout_ms, sizeof(timeout_ms));
        }
#else
        {
            struct timeval timeout = {0, 200000};
            (void)setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO,
                &timeout, sizeof(timeout));
        }
#endif
        if (serve) serve_client(fd);
        abfp_lock(&send_mutex);
        abfp_socket_close(fd);
        abfp_lock(&mutex);
        active_fd = ABFP_INVALID_SOCKET;
        abfp_cond_broadcast();
        abfp_unlock(&mutex);
        abfp_unlock(&send_mutex);
        abfp_lock(&mutex);
        if (!running) { abfp_unlock(&mutex); break; }
        abfp_unlock(&mutex);
    }
#ifdef _WIN32
    return 0;
#else
    return NULL;
#endif
}
bool abfp_transport_start(uint16_t port)
{
    struct sockaddr_in address;
    abfp_socket_t fd;
    int reuse = 1;
    abfp_sync_ensure_init();
    abfp_lock(&mutex);
    if (running || worker_started) { abfp_unlock(&mutex); return false; }
    head = count = 0;
    abfp_unlock(&mutex);
#ifdef _WIN32
    if (!wsa_initialized) {
        WSADATA wsa;
        if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) return false;
        wsa_initialized = true;
    }
#endif
    fd = socket(AF_INET, SOCK_STREAM, 0);
    if (!abfp_socket_valid(fd)) return false;
    (void)setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, (const char *)&reuse, sizeof(reuse));
    memset(&address, 0, sizeof(address));
    address.sin_family = AF_INET;
    {
        const char *bind_address = getenv("ABFP_BIND_ADDRESS");
        if (!bind_address || !*bind_address) bind_address = "127.0.0.1";
        if (inet_pton(AF_INET, bind_address, &address.sin_addr) != 1) {
            abfp_socket_close(fd);
            return false;
        }
    }
    address.sin_port = htons(port);
    if (bind(fd, (struct sockaddr *)&address, sizeof(address)) != 0 || listen(fd, 1) != 0) {
        abfp_socket_close(fd); return false;
    }
    listen_fd = fd;
    abfp_lock(&mutex); running = true; abfp_unlock(&mutex);
#ifdef _WIN32
    worker = (HANDLE)_beginthreadex(NULL, 0, worker_main, NULL, 0, NULL);
    if (!worker) {
        abfp_lock(&mutex); running = false; abfp_unlock(&mutex);
        abfp_socket_close(listen_fd); listen_fd = ABFP_INVALID_SOCKET; return false;
    }
#else
    if (pthread_create(&worker, NULL, worker_main, NULL) != 0) {
        abfp_lock(&mutex); running = false; abfp_unlock(&mutex);
        abfp_socket_close(listen_fd); listen_fd = ABFP_INVALID_SOCKET; return false;
    }
#endif
    worker_started = true;
    return true;
}
bool abfp_transport_has_client(void)
{
    bool connected;
    abfp_sync_ensure_init();
    abfp_lock(&mutex);
    connected = running && abfp_socket_valid(active_fd);
    abfp_unlock(&mutex);
    return connected;
}

bool abfp_transport_wait_for_client(void)
{
    bool connected;
    abfp_sync_ensure_init();
    abfp_lock(&mutex);
    while (running && !abfp_socket_valid(active_fd)) abfp_cond_wait();
    connected = abfp_socket_valid(active_fd);
    abfp_unlock(&mutex);
    return connected;
}

bool abfp_transport_wait_command_ex(abfp_command *out)
{
    if (!out) return false;
    abfp_sync_ensure_init();
    abfp_lock(&mutex);
    while (running && count == 0 && abfp_socket_valid(active_fd)) abfp_cond_wait();
    if (count == 0) { abfp_unlock(&mutex); return false; }
    *out = queue[head]; head = (head + 1) % ABFP_QUEUE_CAPACITY; --count;
    abfp_unlock(&mutex); return true;
}

bool abfp_transport_wait_command(abfp_command_type *out)
{
    abfp_command cmd;
    if (!out || !abfp_transport_wait_command_ex(&cmd)) return false;
    *out = cmd.type;
    return true;
}

void abfp_transport_stop(void)
{
    abfp_socket_t fd;
    abfp_sync_ensure_init();
    abfp_lock(&mutex);
    running = false;
    abfp_cond_broadcast();
    if (abfp_socket_valid(active_fd)) abfp_socket_shutdown(active_fd);
    fd = listen_fd;
    if (abfp_socket_valid(fd)) abfp_socket_shutdown(fd);
    listen_fd = ABFP_INVALID_SOCKET;
    abfp_unlock(&mutex);
    if (abfp_socket_valid(fd)) abfp_socket_close(fd);
    if (worker_started) {
#ifdef _WIN32
        (void)WaitForSingleObject(worker, INFINITE);
        CloseHandle(worker);
        worker = NULL;
#else
        pthread_join(worker, NULL);
#endif
        worker_started = false;
    }
#ifdef _WIN32
    if (wsa_initialized) {
        WSACleanup();
        wsa_initialized = false;
    }
#endif
}


static bool append_json(char **cursor, size_t *remaining, const char *format, ...)
{
    va_list args;
    int written;
    va_start(args, format);
    written = vsnprintf(*cursor, *remaining, format, args);
    va_end(args);
    if (written < 0 || (size_t)written >= *remaining) return false;
    *cursor += written;
    *remaining -= (size_t)written;
    return true;
}

static bool append_json_string(char **cursor, size_t *remaining,
    const char *value, size_t max_length)
{
    size_t i;
    if (!append_json(cursor, remaining, "\"")) return false;
    if (!value) value = "";
    for (i = 0; i < max_length && value[i]; ++i) {
        const unsigned char ch = (unsigned char)value[i];
        switch (ch) {
        case '"':
            if (!append_json(cursor, remaining, "\\\"")) return false;
            break;
        case '\\':
            if (!append_json(cursor, remaining, "\\\\")) return false;
            break;
        case '\b':
            if (!append_json(cursor, remaining, "\\b")) return false;
            break;
        case '\f':
            if (!append_json(cursor, remaining, "\\f")) return false;
            break;
        case '\n':
            if (!append_json(cursor, remaining, "\\n")) return false;
            break;
        case '\r':
            if (!append_json(cursor, remaining, "\\r")) return false;
            break;
        case '\t':
            if (!append_json(cursor, remaining, "\\t")) return false;
            break;
        default:
            if (ch < 0x20) {
                if (!append_json(cursor, remaining, "\\u%04x", (unsigned)ch))
                    return false;
            } else if (!append_json(cursor, remaining, "%c", (int)ch)) {
                return false;
            }
            break;
        }
    }
    return append_json(cursor, remaining, "\"");
}

static bool send_all(abfp_socket_t fd, const char *data, size_t length)
{
    while (length) {
#ifdef _WIN32
        int chunk = length > 65536 ? 65536 : (int)length;
        abfp_io_ssize_t sent = send(fd, data, chunk, 0);
#elif defined(MSG_NOSIGNAL)
        abfp_io_ssize_t sent = send(fd, data, length, MSG_NOSIGNAL);
#else
        abfp_io_ssize_t sent = send(fd, data, length, 0);
#endif
        if (sent < 0 && abfp_socket_interrupted()) continue;
        if (sent <= 0) return false;
        data += sent;
        length -= (size_t)sent;
    }
    return true;
}

bool abfp_transport_publish_state(const abfp_snapshot *snapshot,
    const abfp_event *events, size_t event_count, bool initial_state)
{
    size_t capacity, remaining, i;
    char *buffer, *cursor;
    abfp_socket_t fd;
    bool sent = false;

    if (!snapshot || (snapshot->cell_count && !snapshot->cells) ||
        (snapshot->entity_count && !snapshot->entities) ||
        (snapshot->message_count && !snapshot->messages) ||
        (snapshot->inventory_count && !snapshot->inventory) ||
        (snapshot->spell_count && !snapshot->spells) ||
        (snapshot->save_count && !snapshot->saves) ||
        (snapshot->level_map &&
            (snapshot->level_map->width < 0 || snapshot->level_map->height < 0 ||
             snapshot->level_map->width > ABFP_MAX_LEVEL_MAP_WIDTH ||
             snapshot->level_map->height > ABFP_MAX_LEVEL_MAP_HEIGHT ||
             (snapshot->level_map->width > 0 && snapshot->level_map->height > 0 &&
              !snapshot->level_map->tiles))) ||
        (event_count && !events) || event_count > 4096) return false;
    capacity = 2048 + (size_t)snapshot->cell_count * 96 +
        (size_t)snapshot->entity_count * 512 +
        (size_t)snapshot->message_count * (ABFP_MAX_MESSAGE_LENGTH * 6 + 32) +
        (size_t)snapshot->inventory_count * 512 +
        (size_t)snapshot->spell_count * 256 +
        (size_t)snapshot->save_count * 384 +
        (snapshot->shop && snapshot->shop->active ? (1024 + (size_t)snapshot->shop->item_count * 512) : 64) +
        (snapshot->birth && snapshot->birth->active ? 6144 : 64) +
        (snapshot->level_map && snapshot->level_map->width > 0 && snapshot->level_map->height > 0
            ? (128 + (size_t)snapshot->level_map->width * (size_t)snapshot->level_map->height * 2)
            : 32) +
        event_count * 192;
    buffer = (char *)malloc(capacity);
    if (!buffer) return false;
    cursor = buffer;
    remaining = capacity;

    if (!append_json(&cursor, &remaining,
        "{\"type\":\"state\",\"turn\":%" PRIu64
        ",\"depth\":%d,\"initial\":%s,\"player\":[%d,%d]"
        ",\"player_stats\":[%d,%d,%d,%d,%d,%d,%u,%d,%d,%d,%d,%d],\"player_meta\":[%d,%u,%u,",
        snapshot->turn, snapshot->dungeon_depth,
        initial_state ? "true" : "false", snapshot->player_x, snapshot->player_y,
        snapshot->player.hitpoints, snapshot->player.max_hitpoints,
        snapshot->player.level, snapshot->player.gold,
        snapshot->player.mana, snapshot->player.max_mana,
        (unsigned)snapshot->player.is_dead,
        snapshot->player.exp, snapshot->player.max_exp,
        snapshot->player.armor_class, snapshot->player.speed,
        snapshot->player.food_pct,
        snapshot->player.new_spells,
        (unsigned)snapshot->player.can_choose_spells,
        (unsigned)snapshot->player.has_launcher) ||
        !append_json_string(&cursor, &remaining, snapshot->player.name, sizeof(snapshot->player.name)) ||
        !append_json(&cursor, &remaining, ",") ||
        !append_json_string(&cursor, &remaining, snapshot->player.race_name, sizeof(snapshot->player.race_name)) ||
        !append_json(&cursor, &remaining, ",") ||
        !append_json_string(&cursor, &remaining, snapshot->player.class_name, sizeof(snapshot->player.class_name)) ||
        !append_json(&cursor, &remaining,
            "],\"player_status\":[%u,%d,%d,%d,%d,%d,%d,%d,%d],\"cells\":[",
            (unsigned)snapshot->player.status_flags,
            snapshot->player.recall_turns,
            snapshot->player.next_exp,
            snapshot->player.blows_x100,
            snapshot->player.stats[0],
            snapshot->player.stats[1],
            snapshot->player.stats[2],
            snapshot->player.stats[3],
            snapshot->player.stats[4])) goto done;

    for (i = 0; i < snapshot->cell_count; ++i) {
        const abfp_cell *cell = &snapshot->cells[i];
        if (!append_json(&cursor, &remaining,
            "%s[%d,%d,%d,%u,%u,%u,%u]",
            i ? "," : "", cell->x, cell->y, (int)cell->terrain,
            (unsigned)cell->visible, (unsigned)cell->lit,
            (unsigned)cell->occupied_by_monster,
            (unsigned)cell->occupied_by_object)) goto done;
    }
    if (!append_json(&cursor, &remaining, "],\"entities\":[")) goto done;
    for (i = 0; i < snapshot->entity_count; ++i) {
        const abfp_entity_state *entity = &snapshot->entities[i];
        if (!append_json(&cursor, &remaining,
            "%s[\"%" PRIu64 "\",%d,%d,%d,%d,%d,%d,%d,%d,%d,",
            i ? "," : "", entity->id, entity->x, entity->y,
            (int)entity->type, entity->kind_id, entity->category_id,
            entity->variant_id, entity->hitpoints, entity->max_hitpoints,
            entity->quantity)) goto done;
        if (!append_json_string(&cursor, &remaining, entity->name,
                sizeof(entity->name)) ||
            !append_json(&cursor, &remaining, "]")) goto done;
    }
    if (!append_json(&cursor, &remaining, "],\"events\":[")) goto done;
    for (i = 0; i < event_count; ++i) {
        const abfp_event *event = &events[i];
        if (!append_json(&cursor, &remaining,
            "%s[%d,%" PRIu64 ",\"%" PRIu64 "\",\"%" PRIu64 "\",%d,%d,%d,%d,%d]",
            i ? "," : "", (int)event->type, event->turn,
            event->subject_id, event->target_id, event->from_x,
            event->from_y, event->to_x, event->to_y, event->value)) goto done;
    }
    if (!append_json(&cursor, &remaining, "],\"messages\":[")) goto done;
    for (i = 0; i < snapshot->message_count; ++i) {
        const abfp_message *message = &snapshot->messages[i];
        if (!append_json(&cursor, &remaining, "%s[%d,", i ? "," : "",
                message->type) ||
            !append_json_string(&cursor, &remaining, message->text,
                sizeof(message->text)) ||
            !append_json(&cursor, &remaining, "]")) goto done;
    }
    if (!append_json(&cursor, &remaining, "],\"inventory\":[")) goto done;
    for (i = 0; i < snapshot->inventory_count; ++i) {
        const abfp_inventory_item *item = &snapshot->inventory[i];
        char label_str[2] = { item->label ? item->label : '?', '\0' };
        if (!append_json(&cursor, &remaining, "%s[%d,", i ? "," : "", item->index) ||
            !append_json_string(&cursor, &remaining, label_str, 1) ||
            !append_json(&cursor, &remaining, ",%u,%u,%d,%d,%d,%d,",
                (unsigned)item->equipped, (unsigned)item->flags,
                item->quantity, item->category_id, item->variant_id,
                item->sell_price) ||
            !append_json_string(&cursor, &remaining, item->slot_name,
                sizeof(item->slot_name)) ||
            !append_json(&cursor, &remaining, ",") ||
            !append_json_string(&cursor, &remaining, item->name,
                sizeof(item->name)) ||
            !append_json(&cursor, &remaining, "]")) goto done;
    }
    if (snapshot->shop && snapshot->shop->active) {
        const abfp_shop_state *shop = snapshot->shop;
        if (!append_json(&cursor, &remaining, "],\"shop\":{\"is_home\":%s,\"no_selling\":%s,\"name\":",
                shop->is_home ? "true" : "false",
                shop->no_selling ? "true" : "false") ||
            !append_json_string(&cursor, &remaining, shop->name, sizeof(shop->name)) ||
            !append_json(&cursor, &remaining, ",\"owner\":") ||
            !append_json_string(&cursor, &remaining, shop->owner, sizeof(shop->owner)) ||
            !append_json(&cursor, &remaining, ",\"items\":[")) goto done;
        for (i = 0; i < shop->item_count; ++i) {
            const abfp_shop_item *si = &shop->items[i];
            if (!append_json(&cursor, &remaining, "%s[%d,%d,%d,%d,%d,",
                    i ? "," : "", si->index, si->quantity, si->price,
                    si->category_id, si->variant_id) ||
                !append_json_string(&cursor, &remaining, si->name, sizeof(si->name)) ||
                !append_json(&cursor, &remaining, "]")) goto done;
        }
        if (!append_json(&cursor, &remaining, "]}") ) goto done;
    } else {
        if (!append_json(&cursor, &remaining, "],\"shop\":null")) goto done;
    }

    if (!append_json(&cursor, &remaining, ",\"spells\":[")) goto done;
    for (i = 0; i < snapshot->spell_count; ++i) {
        const abfp_spell_entry *sp = &snapshot->spells[i];
        if (!append_json(&cursor, &remaining, "%s[%d,%d,%d,%d,%d,%u,",
                i ? "," : "", sp->index, sp->book_index, sp->level,
                sp->mana, sp->fail, (unsigned)sp->flags) ||
            !append_json_string(&cursor, &remaining, sp->name, sizeof(sp->name)) ||
            !append_json(&cursor, &remaining, ",") ||
            !append_json_string(&cursor, &remaining, sp->info, sizeof(sp->info)) ||
            !append_json(&cursor, &remaining, "]")) goto done;
    }

    if (snapshot->birth && snapshot->birth->active) {
        const abfp_birth_state *b = snapshot->birth;
        size_t s;
        if (!append_json(&cursor, &remaining,
                "],\"birth\":{\"rolled\":%s,\"no_selling\":%s,\"race\":%d,\"class\":%d,\"points_left\":%d,\"hp\":%d,\"gold\":%d,\"name\":",
                b->rolled ? "true" : "false", b->no_selling ? "true" : "false",
                b->race_index, b->class_index,
                b->points_left, b->hitpoints, b->gold) ||
            !append_json_string(&cursor, &remaining, b->name, sizeof(b->name)) ||
            !append_json(&cursor, &remaining, ",\"stats_base\":[")) goto done;
        for (s = 0; s < ABFP_NUM_STATS; ++s)
            if (!append_json(&cursor, &remaining, "%s%d", s ? "," : "", b->stats_base[s])) goto done;
        if (!append_json(&cursor, &remaining, "],\"stats_total\":[")) goto done;
        for (s = 0; s < ABFP_NUM_STATS; ++s)
            if (!append_json(&cursor, &remaining, "%s%d", s ? "," : "", b->stats_total[s])) goto done;
        if (!append_json(&cursor, &remaining, "],\"points_spent\":[")) goto done;
        for (s = 0; s < ABFP_NUM_STATS; ++s)
            if (!append_json(&cursor, &remaining, "%s%d", s ? "," : "", b->points_spent[s])) goto done;
        if (!append_json(&cursor, &remaining, "],\"points_inc\":[")) goto done;
        for (s = 0; s < ABFP_NUM_STATS; ++s)
            if (!append_json(&cursor, &remaining, "%s%d", s ? "," : "", b->points_inc[s])) goto done;
        if (!append_json(&cursor, &remaining, "],\"races\":[")) goto done;
        for (i = 0; i < b->race_count; ++i) {
            const abfp_birth_option *r = &b->races[i];
            if (!append_json(&cursor, &remaining, "%s[%d,", i ? "," : "", r->index) ||
                !append_json_string(&cursor, &remaining, r->name, sizeof(r->name)) ||
                !append_json(&cursor, &remaining, ",[%d,%d,%d,%d,%d],%d,%d,%u]",
                    r->stat_adj[0], r->stat_adj[1], r->stat_adj[2],
                    r->stat_adj[3], r->stat_adj[4],
                    r->hit_die, r->exp_factor, (unsigned)r->has_magic)) goto done;
        }
        if (!append_json(&cursor, &remaining, "],\"classes\":[")) goto done;
        for (i = 0; i < b->class_count; ++i) {
            const abfp_birth_option *c = &b->classes[i];
            if (!append_json(&cursor, &remaining, "%s[%d,", i ? "," : "", c->index) ||
                !append_json_string(&cursor, &remaining, c->name, sizeof(c->name)) ||
                !append_json(&cursor, &remaining, ",[%d,%d,%d,%d,%d],%d,%d,%u]",
                    c->stat_adj[0], c->stat_adj[1], c->stat_adj[2],
                    c->stat_adj[3], c->stat_adj[4],
                    c->hit_die, c->exp_factor, (unsigned)c->has_magic)) goto done;
        }
        if (!append_json(&cursor, &remaining, "]}")) goto done;
    } else {
        if (!append_json(&cursor, &remaining, "],\"birth\":null")) goto done;
    }

    if (!append_json(&cursor, &remaining, ",\"saves\":[")) goto done;
    for (i = 0; i < snapshot->save_count; ++i) {
        const abfp_save_entry *sv = &snapshot->saves[i];
        if (!append_json(&cursor, &remaining, "%s[", i ? "," : "") ||
            !append_json_string(&cursor, &remaining, sv->name, sizeof(sv->name)) ||
            !append_json(&cursor, &remaining, ",") ||
            !append_json_string(&cursor, &remaining, sv->description, sizeof(sv->description)) ||
            !append_json(&cursor, &remaining, ",%u,%u]",
                (unsigned)sv->is_current, (unsigned)sv->is_dead)) goto done;
    }
    if (snapshot->level_map && snapshot->level_map->width > 0 &&
        snapshot->level_map->height > 0 && snapshot->level_map->tiles) {
        const abfp_level_map *lm = snapshot->level_map;
        size_t total = (size_t)lm->width * (size_t)lm->height;
        size_t pos = 0;
        if (!append_json(&cursor, &remaining, "],\"level_map\":[%d,%d,%d,%d,\"",
                lm->min_x, lm->min_y, lm->width, lm->height)) goto done;
        while (pos < total) {
            uint8_t val = lm->tiles[pos];
            char code = (val <= (uint8_t)ABFP_TERRAIN_LAVA) ? (char)('a' + val) : 'c';
            size_t run = 1;
            while (pos + run < total && lm->tiles[pos + run] == val) ++run;
            if (run >= 3) {
                if (!append_json(&cursor, &remaining, "%zu%c", run, code)) goto done;
            } else {
                size_t k;
                for (k = 0; k < run; ++k) {
                    if (!append_json(&cursor, &remaining, "%c", (int)code)) goto done;
                }
            }
            pos += run;
        }
        if (!append_json(&cursor, &remaining, "\"]")) goto done;
    } else {
        if (!append_json(&cursor, &remaining, "],\"level_map\":null")) goto done;
    }

    if (snapshot->shop_signs && snapshot->shop_sign_count > 0) {
        if (!append_json(&cursor, &remaining, ",\"shop_signs\":[")) goto done;
        for (i = 0; i < snapshot->shop_sign_count; ++i) {
            const abfp_shop_sign *ss = &snapshot->shop_signs[i];
            if (!append_json(&cursor, &remaining, "%s[%d,%d,", i ? "," : "", ss->x, ss->y) ||
                !append_json_string(&cursor, &remaining, ss->name, sizeof(ss->name)) ||
                !append_json(&cursor, &remaining, "]")) goto done;
        }
        if (!append_json(&cursor, &remaining, "]")) goto done;
    }

    if (snapshot->monster_lore && snapshot->monster_lore->active) {
        const abfp_monster_lore *ml = snapshot->monster_lore;
        if (!append_json(&cursor, &remaining,
                ",\"monster_lore\":{\"kind_id\":%d,\"unique\":%s,\"level\":%d,\"speed\":%d,\"ac\":%d,\"avg_hp\":%d,\"kills\":%d,\"total_kills\":%d,\"deaths\":%d,\"name\":",
                ml->kind_id, ml->is_unique ? "true" : "false",
                ml->level, ml->speed, ml->ac, ml->avg_hp,
                ml->kills, ml->total_kills, ml->deaths) ||
            !append_json_string(&cursor, &remaining, ml->name, sizeof(ml->name)) ||
            !append_json(&cursor, &remaining, ",\"body\":") ||
            !append_json_string(&cursor, &remaining, ml->body, sizeof(ml->body)) ||
            !append_json(&cursor, &remaining, "}}\n")) goto done;
    } else {
        if (!append_json(&cursor, &remaining, ",\"monster_lore\":null}\n")) goto done;
    }

    abfp_sync_ensure_init();
    abfp_lock(&send_mutex);
    abfp_lock(&mutex);
    fd = active_fd;
    abfp_unlock(&mutex);
    if (abfp_socket_valid(fd)) {
        sent = send_all(fd, buffer, (size_t)(cursor - buffer));
        if (!sent) abfp_socket_shutdown(fd);
    }
    abfp_unlock(&send_mutex);

done:
    free(buffer);
    return sent;
}
