    log("Starting MR.CLIPS automatic clipping")
    source_url = os.environ.get("SOURCE_URL", "").strip()
    if source_url:
        job_id = submit_source_url(source_url)
        count = process_job(job_id, {"type": "user_supplied_url", "url": source_url})
        log(f"Finished successfully: {count} clip(s) from the supplied long-form source")
        return 0

    candidates = discover_candidates()
    if not candidates:
        log("No Twitch clips passed the duration and URL checks")
        return 1
    log(f"Ranked {len(candidates)} eligible clips across all channels; trying the top {min(MAX_CANDIDATES, len(candidates))}")
    for rank, candidate in enumerate(candidates[:MAX_CANDIDATES], start=1):
        log(f"Candidate #{rank}: {candidate.channel} | score={candidate.score:.3f} | views={candidate.views:,} | {candidate.title}")
        try:
            if not download_clip(candidate):
                continue
            job_id = submit_file(CHUNK_PATH)
            count = process_job(job_id, {
                "type": "twitch_clip",
                "channel": candidate.channel,
                "handle": candidate.handle,
                "url": candidate.url,
                "title": candidate.title,
                "views_at_discovery": candidate.views,
                "source_duration_seconds": candidate.duration,
                "discovery_score": candidate.score,
            })
            log(f"Finished successfully: {count} clip(s) from {candidate.channel}")
            return 0
        except Exception as exc:
            log(f"Candidate failed; trying the next one: {type(exc).__name__}: {exc}")
        finally:
            CHUNK_PATH.unlink(missing_ok=True)
            Path(str(CHUNK_PATH) + ".part").unlink(missing_ok=True)
    log("All candidate attempts failed; no clips were produced")
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("Interrupted")
        raise SystemExit(130)
    except Exception as exc:
        log(f"Fatal error: {type(exc).__name__}: {exc}")
        raise SystemExit(1)
