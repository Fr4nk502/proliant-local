#!/usr/bin/env python3
"""Latido del servidor proliant hacia Healthchecks.io.

Corre en el propio servidor (fuera de Docker), como servicio systemd, con la librería estándar.

Cada INTERVAL segundos hace trabajo real y solo avisa "sigo vivo" si todo salió bien:
  - Check «servidor»: escritura + fsync en el disco con tiempo máximo, contenedores esperados arriba,
    watchdog de hardware activo.
  - Check «sync_stock»: el último "Ciclo completado" del worker es reciente.
Si algo falla envía /fail con el motivo; si el servidor o el disco se cuelgan no sale ningún aviso y
Healthchecks da la alarma por falta de latidos.

Al arrancar compara con el arranque anterior: si no se cerró de forma ordenada envía /fail
("reinicio inesperado": watchdog, corte de luz o bloqueo) y el aviso de recuperación llega después.

Uso:
    monitor.py run                        servicio (bucle infinito)
    monitor.py check [--dry-run]          una sola ronda de comprobaciones
    monitor.py disk-events --since 'AAAA-MM-DD HH:MM:SS' [--until ...]   eventos de disco del kernel en un intervalo
    monitor.py boot-report [--boot -1] [--dry-run]   qué diría el informe de arranque
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ENV_FILE = os.environ.get("PROLIANT_MONITOR_ENV", "/etc/proliant-monitor.env")
STATE_DIR = os.environ.get("PROLIANT_MONITOR_STATE", "/var/lib/proliant-monitor")
BOOT_MARK = "/run/proliant-monitor.boot-reported"
STATE_FILE = os.path.join(STATE_DIR, "state.json")
DISK_SCAN_FILE = os.path.join(STATE_DIR, "disk_scan.txt")
WATCHDOG_STATE = "/sys/class/watchdog/watchdog0/state"
TAIL_BYTES = 400_000
PING_TIMEOUT = 15
PING_RETRIES = 3
BOOT_GRACE_MINUTES = 15  # tras arrancar, el worker aún no ha completado su primer ciclo
# Brecha entre el último registro del arranque anterior y el kernel del nuevo. Referencias medidas en este servidor:
# ~113 s con corte de energía/reinicio inmediato y ~155 s con congelamiento + reinicio del watchdog (≈ 40 s más).
SHORT_GAP_SECONDS = 135

DEFAULTS = {
    "INTERVAL": "300",
    "DISK_TIMEOUT": "30",
    "SYNC_MAX_AGE_MIN": "45",
    "SYNC_LOG": "/opt/lapalma/sync_stock/logs/sync_history.log",
    "CONTAINERS": "sync_stock_worker,sync_stock_app,lapalma-tv,lapalma_registro_backend,postgres_maestro",
    "HTTP_CHECKS": "http://127.0.0.1:5000/,http://127.0.0.1:3000/",
    "UPS_NAME": "members-ups@localhost",
    "SMART_DEVICE": "/dev/sda",
}


def log(msg):
    print(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def load_config(path=ENV_FILE):
    cfg = dict(DEFAULTS)
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            cfg[key.strip()] = value.strip()
    return cfg


# --- Envío a Healthchecks ----------------------------------------------------------------------

def ping(url, ok, body, dry_run=False):
    """Envía un latido (ok=True) o un fallo (ok=False). Nunca escribe la URL en el log."""
    if not url:
        log("SIN URL configurada: no se envía el aviso")
        return False
    estado = "OK" if ok else "FALLO"
    if dry_run:
        log(f"(simulado) aviso {estado}:\n    " + body.replace("\n", "\n    "))
        return True
    target = url if ok else url.rstrip("/") + "/fail"
    last_error = ""
    for intento in range(1, PING_RETRIES + 1):
        try:
            req = urllib.request.Request(target, data=body.encode("utf-8")[:90_000], method="POST")
            with urllib.request.urlopen(req, timeout=PING_TIMEOUT) as resp:
                if resp.status == 200:
                    log(f"aviso {estado} enviado")
                    return True
                last_error = f"HTTP {resp.status}"
        except urllib.error.HTTPError as e:
            last_error = f"HTTP {e.code}"
        except Exception as e:  # red caída, DNS, tiempo agotado
            last_error = type(e).__name__
        if intento < PING_RETRIES:
            time.sleep(10)
    log(f"aviso {estado} NO enviado ({last_error})")
    return False


# --- Comprobaciones ----------------------------------------------------------------------------

def run_with_timeout(fn, timeout):
    """Ejecuta fn en un hilo; devuelve (terminó, resultado). Si el disco se cuelga, el hilo queda
    bloqueado pero el servicio sigue y simplemente no avisa."""
    box = {}

    def work():
        try:
            box["value"] = fn()
        except Exception as e:
            box["error"] = f"{type(e).__name__}: {e}"

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        return False, None
    if "error" in box:
        return True, Exception(box["error"])
    return True, box.get("value")


_disk_thread_busy = threading.Event()


def check_disk(cfg):
    if _disk_thread_busy.is_set():
        return "la prueba de escritura anterior sigue bloqueada (disco colgado)"

    def write_probe():
        _disk_thread_busy.set()
        try:
            os.makedirs(STATE_DIR, exist_ok=True)
            path = os.path.join(STATE_DIR, "probe")
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"{time.time()}\n")
                f.flush()
                os.fsync(f.fileno())
        finally:
            _disk_thread_busy.clear()
        return True

    done, value = run_with_timeout(write_probe, float(cfg["DISK_TIMEOUT"]))
    if not done:
        return f"escritura+fsync sin respuesta en {cfg['DISK_TIMEOUT']} s"
    if isinstance(value, Exception):
        return f"error de escritura en disco: {value}"
    return None


def check_containers(cfg):
    expected = [c.strip() for c in cfg["CONTAINERS"].split(",") if c.strip()]
    try:
        out = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True,
                             timeout=30)
    except subprocess.TimeoutExpired:
        return "docker no responde (30 s)"
    except FileNotFoundError:
        return "docker no está instalado"
    if out.returncode != 0:
        return f"docker ps falló: {out.stderr.strip()[:120]}"
    running = set(out.stdout.split())
    missing = [c for c in expected if c not in running]
    return f"contenedores caídos: {', '.join(missing)}" if missing else None


def check_watchdog():
    try:
        with open(WATCHDOG_STATE, encoding="utf-8") as f:
            state = f.read().strip()
    except OSError:
        return "el watchdog de hardware no existe (/sys/class/watchdog/watchdog0)"
    return None if state == "active" else f"watchdog de hardware en estado '{state}' (debía estar 'active')"


def check_http(cfg):
    urls = [u.strip() for u in cfg.get("HTTP_CHECKS", "").split(",") if u.strip()]
    if not urls:
        return None
    failed = []
    for url in urls:
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status >= 500:
                    failed.append(f"{url} (HTTP {resp.status})")
        except urllib.error.HTTPError as e:
            if e.code >= 500:
                failed.append(f"{url} (HTTP {e.code})")
        except Exception as e:
            failed.append(f"{url} ({type(e).__name__})")
    return f"web sin respuesta: {', '.join(failed)}" if failed else None


def parse_upsc(text):
    data = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        data[key.strip()] = val.strip()
    return data


def check_ups(cfg):
    """Devuelve (problema o None, resumen_corto)."""
    ups_name = cfg.get("UPS_NAME", "").strip()
    if not ups_name:
        return None, ""
    try:
        out = subprocess.run(["upsc", ups_name], capture_output=True, text=True, timeout=15)
    except subprocess.TimeoutExpired:
        return f"UPS ({ups_name}) no responde (15 s)", ""
    except FileNotFoundError:
        return None, ""
    if out.returncode != 0:
        err = (out.stderr or out.stdout).strip().splitlines()
        msg = err[-1][:120] if err else f"código {out.returncode}"
        return f"UPS sin comunicación ({ups_name}): {msg}", ""
    data = parse_upsc(out.stdout)
    status = data.get("ups.status", "")
    charge = data.get("battery.charge", "?")
    load = data.get("ups.load", "?")
    volt = data.get("input.voltage", "?")
    summary = f"UPS ({status or '?'} {charge}%, carga {load}%, red {volt}V)"
    tokens = set(status.split())
    if "OL" not in tokens:
        return f"UPS en alerta [{status or 'desconocido'}]: batería {charge}%, carga {load}%, red {volt}V", summary
    if "LB" in tokens or "FSD" in tokens:
        return f"UPS batería crítica [{status}]: batería {charge}%, carga {load}%", summary
    return None, summary


def uptime_seconds():
    with open("/proc/uptime", encoding="utf-8") as f:
        return float(f.read().split()[0])


CYCLE_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ - \w+ - .*Ciclo completado")


def last_cycle_time(path):
    """Hora del último «Ciclo completado» en el log del worker (hora local)."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - TAIL_BYTES))
        text = f.read().decode("utf-8", errors="replace")
    found = None
    for line in text.splitlines():
        m = CYCLE_RE.match(line)
        if m:
            found = m.group(1)
    return datetime.datetime.strptime(found, "%Y-%m-%d %H:%M:%S") if found else None


def check_sync_stock(cfg):
    """Devuelve (problema o None, detalle)."""
    done, value = run_with_timeout(lambda: last_cycle_time(cfg["SYNC_LOG"]), 30)
    if not done:
        return "no se pudo leer el log de sync_stock (30 s): disco colgado", ""
    if isinstance(value, Exception):
        return f"no se pudo leer el log de sync_stock: {value}", ""
    if value is None:
        return "no hay ningún «Ciclo completado» reciente en el log de sync_stock", ""
    edad_min = (datetime.datetime.now() - value).total_seconds() / 60
    detalle = f"último ciclo completado: {value:%Y-%m-%d %H:%M:%S} (hace {edad_min:.0f} min)"
    if edad_min > float(cfg["SYNC_MAX_AGE_MIN"]):
        if uptime_seconds() < BOOT_GRACE_MINUTES * 60:
            return None, detalle + " | arranque reciente, esperando el primer ciclo"
        return f"sync_stock no completa ciclos: {detalle}", detalle
    return None, detalle


# Eventos del kernel que indican que el disco o su enlace dejaron de responder o fallaron. Se evita a propósito
# «SATA link up/down» y «configured for», que aparecen en un arranque normal.
DISK_EVENT_RE = re.compile(
    r"ata\d+(\.\d+)?: (exception Emask|failed command|hard resetting link|SRST failed|COMRESET failed|"
    r"link is slow to respond|reset failed|limiting speed|qc timeout|error: \{)"
    r"|I/O error, dev |Buffer I/O error|EXT4-fs error|EXT4-fs \(.+\): .*(read-only|error)|"
    r"blk_update_request|task abort|Aborting command")
MAX_EVENT_LINES = 8


def scan_disk_events(since, until):
    """Líneas del kernel entre dos instantes (hora local) que coinciden con DISK_EVENT_RE."""
    out = subprocess.run(
        ["journalctl", "-k", "--no-pager", "-q", "-o", "short-iso",
         "--since", f"{since:%Y-%m-%d %H:%M:%S}", "--until", f"{until:%Y-%m-%d %H:%M:%S}"],
        capture_output=True, text=True, timeout=60)
    return [ln for ln in out.stdout.splitlines() if DISK_EVENT_RE.search(ln)]


def format_disk_events(lines):
    shown = [ln[:19].replace("T", " ") + " " + ln.split("kernel:", 1)[-1].strip()[:150] for ln in lines[:MAX_EVENT_LINES]]
    more = f" (+{len(lines) - MAX_EVENT_LINES} más)" if len(lines) > MAX_EVENT_LINES else ""
    return (f"{len(lines)} evento(s) del disco en el kernel desde la ronda anterior{more}:\n" + "\n".join(shown))


def check_disk_events(cfg, dry_run=False, since=None, until=None):
    """Avisa de paradas del disco que se recuperaron solas (no las ve la prueba de escritura de 30 s).
    La hora de la última lectura se guarda en disco para no repetir un evento ni perder los de un reinicio."""
    now = until or datetime.datetime.now()

    def work():
        start = since
        if start is None:
            try:
                with open(DISK_SCAN_FILE, encoding="utf-8") as f:
                    start = datetime.datetime.fromisoformat(f.read().strip())
            except (OSError, ValueError):
                start = now  # primera ejecución: no se revisa el pasado
        events = scan_disk_events(start, now)
        if not dry_run and since is None:
            os.makedirs(STATE_DIR, exist_ok=True)
            with open(DISK_SCAN_FILE, "w", encoding="utf-8") as f:
                f.write(now.isoformat(timespec="seconds"))
        return events

    done, value = run_with_timeout(work, 90)
    if not done:
        return "no se pudo leer el registro del kernel (90 s): posible disco colgado"
    if isinstance(value, Exception):
        log(f"no se pudo revisar el registro del kernel: {value}")
        return None
    return format_disk_events(value) if value else None


def run_checks(cfg, dry_run=False, send_server=True):
    """Una ronda: devuelve (problemas del servidor, problemas de sync_stock)."""
    ups_problem, ups_summary = check_ups(cfg)
    server_problems = [p for p in (check_disk(cfg), check_containers(cfg), check_http(cfg),
                                   check_watchdog(), ups_problem,
                                   check_disk_events(cfg, dry_run)) if p]
    sync_problem, sync_detail = check_sync_stock(cfg)
    up = datetime.timedelta(seconds=int(uptime_seconds()))
    base = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} | encendido hace {up}"

    if send_server:
        if server_problems:
            ping(cfg.get("HC_SERVIDOR"), False, base + "\n" + "\n".join(server_problems), dry_run)
        else:
            ok_msg = "disco, contenedores, web, watchdog y registro del kernel OK"
            if ups_summary:
                ok_msg += f" | {ups_summary}"
            ping(cfg.get("HC_SERVIDOR"), True, base + "\n" + ok_msg, dry_run)
    else:
        log("latido del servidor omitido en esta ronda (se mantiene la alerta de reinicio)")

    if sync_problem:
        ping(cfg.get("HC_SYNC_STOCK"), False, base + "\n" + sync_problem, dry_run)
    else:
        ping(cfg.get("HC_SYNC_STOCK"), True, base + "\n" + sync_detail, dry_run)
    return server_problems, sync_problem


# --- Informe de arranque -----------------------------------------------------------------------

def journal_edges(boot):
    """(primera línea, última línea, últimas 40 líneas) del arranque indicado, o None."""
    base_cmd = ["journalctl", "-b", str(boot), "--no-pager", "-q", "-o", "short-iso"]
    try:
        tail_out = subprocess.run(base_cmd + ["-n", "40"], capture_output=True, text=True, timeout=60)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    tail = [ln for ln in tail_out.stdout.splitlines() if ln.strip()]
    if tail_out.returncode != 0 or not tail:
        return None
    first = tail[0]
    try:
        proc = subprocess.Popen(base_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            for raw in proc.stdout:
                if raw.strip():
                    first = raw.rstrip("\r\n")
                    break
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    except OSError:
        pass
    return first, tail[-1], tail


def parse_iso(line):
    try:
        return datetime.datetime.fromisoformat(line[:19])
    except ValueError:
        return None


def power_button_events():
    """Pulsaciones del botón de encendido registradas por el BMC (hora local)."""
    try:
        out = subprocess.run(["ipmitool", "sel", "elist"], capture_output=True, text=True, timeout=60)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []
    events = []
    for line in out.stdout.splitlines():
        if "Button" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        try:
            events.append(datetime.datetime.strptime(f"{parts[1]} {parts[2].split()[0]}", "%d/%m/%y %H:%M:%S"))
        except ValueError:
            continue
    return events


def read_ssd_counters(cfg):
    """Contadores SMART del SSD que ayudan a distinguir un corte de energía de un reinicio."""
    try:
        out = subprocess.run(["smartctl", "-A", cfg["SMART_DEVICE"]], capture_output=True, text=True, timeout=30)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return {}
    counters = {}
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 10 and parts[1] in ("Power_Cycle_Count", "Unsafe_Shutdown_Count"):
            try:
                counters[parts[1]] = int(parts[9])
            except ValueError:
                pass
    return counters


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(cfg):
    """Guarda los contadores del SSD de este arranque para compararlos en el siguiente."""
    counters = read_ssd_counters(cfg)
    if not counters:
        return
    counters["saved"] = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}"
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(counters, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATE_FILE)


def classify(button, gap_seconds, power_cycle_delta):
    """
    Veredicto orientativo de un reinicio sin apagado ordenado: (texto, líneas de evidencia).
    El watchdog necesita ~40 s tras el congelamiento, así que su brecha es más larga que la de un corte de
    energía; y solo un corte de energía hace subir el contador de ciclos de energía del SSD.
    """
    evidence = []
    short = None if gap_seconds is None else gap_seconds < SHORT_GAP_SECONDS
    if gap_seconds is not None:
        evidence.append(f"Brecha entre el último registro y el arranque: {gap_seconds:.0f} s "
                        f"({'corta' if short else 'larga'}; referencia en este servidor: ~113 s con corte inmediato, "
                        f"~155 s con congelamiento + watchdog).")
    lost_power = None if power_cycle_delta is None else power_cycle_delta >= 1
    if lost_power is not None:
        evidence.append("SSD: su contador de ciclos de energía " +
                        (f"subió {power_cycle_delta}: el disco perdió alimentación." if lost_power
                         else "no cambió: el disco siguió alimentado."))
    if button:
        verdict = "REINICIO MANUAL forzado: el BMC registró una pulsación del botón de encendido."
    elif lost_power and short is not False:
        verdict = "PROBABLE CORTE DE ENERGÍA (o reinicio de la alimentación): el SSD perdió corriente y el reinicio fue inmediato."
    elif lost_power:
        verdict = "POSIBLE CORTE DE ENERGÍA: el SSD perdió alimentación, aunque la brecha es larga."
    elif lost_power is False and short is False:
        verdict = "PROBABLE CONGELAMIENTO con reinicio por WATCHDOG: el SSD siguió alimentado y la brecha es larga."
    elif lost_power is False:
        verdict = "Reinicio rápido SIN pérdida de alimentación del SSD: causa indeterminada."
    else:
        verdict = "Causa indeterminada (watchdog, corte de energía o bloqueo): faltan datos para distinguirlos."
    return verdict, evidence


def boot_report(cfg, boot=-1):
    """Devuelve (estado, texto): estado 'clean', 'unclean' o 'unknown'."""
    edges = journal_edges(boot)
    if edges is None:
        return "unknown", f"No hay registro del arranque anterior (journalctl -b {boot})."
    first, last, tail = edges
    t_first, t_last = parse_iso(first), parse_iso(last)
    clean = any("systemd-shutdown" in ln or "Journal stopped" in ln for ln in tail)
    boot_time = datetime.datetime.now() - datetime.timedelta(seconds=uptime_seconds())
    dur = f"{t_last - t_first}" if t_first and t_last else "?"
    info = f"arranque anterior: {first[:19].replace('T', ' ')} → {last[:19].replace('T', ' ')} (duró {dur})"
    if clean:
        return "clean", f"Arranque normal: el apagado anterior fue ordenado.\n{info}"

    button = [e for e in power_button_events()
              if t_last and t_last - datetime.timedelta(minutes=2) <= e <= boot_time + datetime.timedelta(minutes=5)]
    gap = (boot_time - t_last).total_seconds() if t_last else None
    now_counters, previous = read_ssd_counters(cfg), load_state()
    delta = None
    if "Power_Cycle_Count" in now_counters and "Power_Cycle_Count" in previous:
        delta = now_counters["Power_Cycle_Count"] - previous["Power_Cycle_Count"]
    verdict, evidence = classify(bool(button), gap, delta)
    if "Unsafe_Shutdown_Count" in now_counters and "Unsafe_Shutdown_Count" in previous:
        evidence.append(f"SSD: apagados inesperados acumulados {now_counters['Unsafe_Shutdown_Count']} "
                        f"(+{now_counters['Unsafe_Shutdown_Count'] - previous['Unsafe_Shutdown_Count']}).")
    return "unclean", "\n".join([
        "REINICIO INESPERADO: el arranque anterior no terminó con un apagado ordenado.",
        f"Veredicto orientativo: {verdict}", *evidence, info,
        f"Último registro: {last[:150].replace('T', ' ', 1)}"])


def send_boot_report(cfg, boot=-1, dry_run=False):
    estado, texto = boot_report(cfg, boot)
    log(f"informe de arranque: {estado}")
    ok = estado != "unclean"
    sent = ping(cfg.get("HC_SERVIDOR"), ok, texto, dry_run)
    return sent, estado


# --- Servicio ----------------------------------------------------------------------------------

def run_service(cfg):
    log(f"servicio iniciado (cada {cfg['INTERVAL']} s)")
    skip_server = False
    while True:
        if not os.path.exists(BOOT_MARK):
            sent, estado = send_boot_report(cfg)
            if sent:
                open(BOOT_MARK, "w", encoding="utf-8").write(estado + "\n")
                skip_server = estado == "unclean"
                save_state(cfg)  # los contadores de este arranque se comparan en el siguiente
        if not os.path.exists(STATE_FILE):
            save_state(cfg)
        try:
            run_checks(cfg, send_server=not skip_server)
            skip_server = False
        except Exception as e:  # el servicio no debe morir por una ronda fallida
            log(f"ERROR en la ronda de comprobaciones: {type(e).__name__}: {e}")
        time.sleep(float(cfg["INTERVAL"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    chk = sub.add_parser("check")
    chk.add_argument("--dry-run", action="store_true")
    de = sub.add_parser("disk-events")
    de.add_argument("--since", required=True, help="AAAA-MM-DD HH:MM:SS (hora local)")
    de.add_argument("--until", default=None)
    br = sub.add_parser("boot-report")
    br.add_argument("--boot", type=int, default=-1)
    br.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cfg = load_config()
    if args.cmd == "run":
        run_service(cfg)
    elif args.cmd == "disk-events":
        since = datetime.datetime.fromisoformat(args.since)
        until = datetime.datetime.fromisoformat(args.until) if args.until else datetime.datetime.now()
        print(check_disk_events(cfg, dry_run=True, since=since, until=until) or "sin eventos de disco")
    elif args.cmd == "check":
        server, sync = run_checks(cfg, dry_run=args.dry_run)
        print("servidor:", server or "OK")
        print("sync_stock:", sync or "OK")
    else:
        send_boot_report(cfg, args.boot, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
