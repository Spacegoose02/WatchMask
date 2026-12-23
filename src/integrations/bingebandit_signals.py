"""Mirror watches in Watchmask to the user's BingeBandit server.

Completing a movie, show or season, or watching a single episode, marks it
watched on BingeBandit. Moving a movie out of Completed, or deleting an
episode's last play, marks it unwatched again. Shows are never unmarked:
a show leaves Completed on its own when a new episode airs.
"""

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from app.models import TV, Episode, MediaTypes, Movie, Season, Sources, Status
from integrations.models import BingeBanditAccount

# Plays that came from BingeBandit's own webhook are already watched there.
BINGEBANDIT_ENTRY_SOURCE = "bingebandit"


def _side_effects_suppressed(kwargs):
    from app.signals import media_change_side_effects_suppressed

    return kwargs.get("raw") or media_change_side_effects_suppressed()


def _push_enabled(user_id):
    return BingeBanditAccount.objects.filter(
        user_id=user_id,
        push_watched=True,
    ).exists()


def _queue_push(user_id, media_type, tmdb_id, **kwargs):
    from integrations.tasks import push_bingebandit_watched

    transaction.on_commit(
        lambda: push_bingebandit_watched.delay(user_id, media_type, tmdb_id, **kwargs),
    )


@receiver(post_save, sender=Movie)
@receiver(post_save, sender=TV)
def push_completion_to_bingebandit(sender, instance, created, **kwargs):
    """Queue a watched push when a movie or show becomes Completed.

    A movie that leaves Completed is queued as unwatched.
    """
    if _side_effects_suppressed(kwargs):
        return
    completed = instance.status == Status.COMPLETED.value
    if created:
        if not completed:
            return
    elif not instance.tracker.has_changed("status") or (
        not completed
        and (
            sender is not Movie
            or instance.tracker.previous("status") != Status.COMPLETED.value
        )
    ):
        return
    item = instance.item
    if item.source != Sources.TMDB.value or item.media_type not in (
        MediaTypes.MOVIE.value,
        MediaTypes.TV.value,
    ):
        return
    if not _push_enabled(instance.user_id):
        return
    if completed:
        _queue_push(instance.user_id, item.media_type, item.media_id)
    else:
        _queue_push(instance.user_id, item.media_type, item.media_id, watched=False)


@receiver(post_save, sender=Season)
def push_season_completion_to_bingebandit(sender, instance, created, **kwargs):
    """Queue a watched push for the season when a season becomes Completed."""
    if _side_effects_suppressed(kwargs):
        return
    if instance.status != Status.COMPLETED.value:
        return
    if not created and not instance.tracker.has_changed("status"):
        return
    item = instance.item
    if item.source != Sources.TMDB.value or item.season_number is None:
        return
    if not _push_enabled(instance.user_id):
        return
    _queue_push(
        instance.user_id,
        MediaTypes.TV.value,
        item.media_id,
        season_number=item.season_number,
    )


def _episode_target(instance):
    """Return (user_id, show tmdb_id, season, episode) for a TMDB episode."""
    item = instance.item
    if (
        item is None
        or item.source != Sources.TMDB.value
        or item.season_number is None
        or item.episode_number is None
    ):
        return None
    return (
        instance.related_season.user_id,
        item.media_id,
        item.season_number,
        item.episode_number,
    )


@receiver(post_save, sender=Episode)
def push_episode_watch_to_bingebandit(sender, instance, created, **kwargs):
    """Queue a watched push when a single episode is watched."""
    if _side_effects_suppressed(kwargs):
        return
    if instance.rating_only or instance.entry_source == BINGEBANDIT_ENTRY_SOURCE:
        return
    if instance.status != Status.COMPLETED.value:
        return
    if not created and not instance.tracker.has_changed("status"):
        return
    target = _episode_target(instance)
    if target is None:
        return
    user_id, tmdb_id, season_number, episode_number = target
    if not _push_enabled(user_id):
        return
    _queue_push(
        user_id,
        MediaTypes.TV.value,
        tmdb_id,
        season_number=season_number,
        episode_number=episode_number,
    )


def _deleted_directly(origin):
    """Tell whether episode plays were deleted, rather than a season, show or account."""
    model = getattr(origin, "model", None) or type(origin)
    return model is Episode


@receiver(post_delete, sender=Episode)
def push_episode_unwatch_to_bingebandit(sender, instance, origin=None, **kwargs):
    """Queue an unwatched push when an episode's last play is deleted.

    Only for plays deleted on their own: deleting a whole show or season from
    Watchmask stops tracking it, it doesn't mean it was never watched.
    """
    from app.signals import media_change_side_effects_suppressed

    if media_change_side_effects_suppressed() or not _deleted_directly(origin):
        return
    if instance.rating_only or instance.status != Status.COMPLETED.value:
        return
    try:
        target = _episode_target(instance)
    except Season.DoesNotExist:
        return
    if target is None:
        return
    user_id, tmdb_id, season_number, episode_number = target
    if Episode.objects.filter(
        related_season_id=instance.related_season_id,
        item_id=instance.item_id,
        status=Status.COMPLETED.value,
    ).exists():
        return
    if not _push_enabled(user_id):
        return
    _queue_push(
        user_id,
        MediaTypes.TV.value,
        tmdb_id,
        season_number=season_number,
        episode_number=episode_number,
        watched=False,
    )
