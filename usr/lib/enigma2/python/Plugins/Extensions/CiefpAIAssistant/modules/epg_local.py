from enigma import eEPGCache


def get_current_service():
    try:
        from Screens.InfoBar import InfoBar
        if InfoBar.instance:
            playing = InfoBar.instance.session.nav.getCurrentlyPlayingServiceReference()
            if playing:
                return playing
            sl = InfoBar.instance.servicelist
            if sl:
                if hasattr(sl, "getCurrent") and callable(sl.getCurrent):
                    return sl.getCurrent()
    except Exception:
        pass
    return None


def _epg_event_to_dict(event):
    if not event:
        return None
    try:
        return {
            "begin": int(event.getBeginTime()) if hasattr(event, "getBeginTime") else None,
            "duration": int(event.getDuration()) if hasattr(event, "getDuration") else None,
            "name": event.getEventName() or "",
            "short": event.getShortDescription() or "",
            "ext": event.getExtendedDescription() or "",
        }
    except Exception:
        return None


def get_epg_event_list(max_items=10, service=None):
    if service is None:
        service = get_current_service()
    if not service:
        return []
    epg = eEPGCache.getInstance()
    out = []
    try:
        cur = epg.lookupEventTime(service, -1, 0)
        cur_d = _epg_event_to_dict(cur)
        if not cur_d or not cur_d.get("name"):
            return []
        out.append(cur_d)
        t = cur_d.get("begin")
        dur = cur_d.get("duration")
        if not t or not dur:
            return out
        next_time = int(t) + int(dur) + 1
        for _ in range(max_items - 1):
            ev = epg.lookupEventTime(service, next_time, 0)
            ev_d = _epg_event_to_dict(ev)
            if not ev_d or not ev_d.get("name"):
                break
            out.append(ev_d)
            b = ev_d.get("begin")
            d = ev_d.get("duration")
            if not b or not d:
                break
            next_time = int(b) + int(d) + 1
    except Exception:
        pass
    return out