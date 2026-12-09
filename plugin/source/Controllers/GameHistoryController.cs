using JellyBlindTest.Services;
using MediaBrowser.Controller.Entities.Audio;
using MediaBrowser.Controller.Library;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace JellyBlindTest.Controllers;

[ApiController]
[Authorize]
[Route("jellyblindtest")]
public sealed class GameHistoryController : ControllerBase
{
    private const int MaxRounds = 160;
    private readonly GameStore _store;
    private readonly ILibraryManager _library;
    private readonly IUserManager _users;

    public GameHistoryController(GameStore store, ILibraryManager library, IUserManager users)
    {
        _store = store;
        _library = library;
        _users = users;
    }

    [HttpPost("games")]
    public IActionResult SaveGame([FromBody] SaveGameRequest request)
    {
        if (!TryGetUserId(out var userId)) return Unauthorized();
        if (request.Id == Guid.Empty || request.TrackIds is null || request.TrackIds.Length is < 1 or > MaxRounds
            || request.TrackIds.Any(id => id == Guid.Empty)
            || request.Score < 0 || request.Score > request.TrackIds.Length * 2
            || request.GuessingSeconds is < 1 or > 150 || request.RevealSeconds is < 1 or > 30)
        {
            return BadRequest("Invalid completed game.");
        }

        if (!CanAccessTracks(userId, request.TrackIds)) return Forbid();
        if (request.ChallengeId is not null)
        {
            var data = _store.Snapshot();
            var challenge = data.Challenges.FirstOrDefault(item => item.Id == request.ChallengeId);
            var original = data.Games.FirstOrDefault(game => game.Id == challenge?.GameId);
            if (original is null || !original.TrackIds.SequenceEqual(request.TrackIds)
                || original.GuessingSeconds != request.GuessingSeconds
                || original.RevealSeconds != request.RevealSeconds
                || original.SongYearMode != request.SongYearMode)
            {
                return BadRequest("The completed game does not match the challenge.");
            }
        }

        var game = new GameRecord(request.Id, userId, request.TrackIds, request.Score,
            request.GuessingSeconds, request.RevealSeconds, request.SongYearMode, request.ChallengeId, DateTimeOffset.UtcNow);
        return _store.AddGame(game) ? Ok(new { saved = true }) : Conflict("This game ID is already in use.");
    }

    [HttpPost("games/{gameId:guid}/challenge")]
    public IActionResult CreateChallenge(Guid gameId)
    {
        if (!TryGetUserId(out var userId)) return Unauthorized();
        var challenge = _store.AddChallenge(gameId, userId);
        return challenge is null ? NotFound() : Ok(new { id = challenge.Id });
    }

    [HttpGet("leaderboard")]
    public IActionResult GetLeaderboard()
    {
        if (!TryGetUserId(out _)) return Unauthorized();
        var leaderboard = _store.Snapshot().Games
            .GroupBy(game => game.UserId)
            .Select(group => new { userId = group.Key, name = UserName(group.Key), games = group.Count() })
            .OrderByDescending(item => item.games)
            .ThenBy(item => item.name, StringComparer.OrdinalIgnoreCase);
        return Ok(leaderboard);
    }

    [HttpGet("challenges")]
    public IActionResult GetChallenges()
    {
        if (!TryGetUserId(out _)) return Unauthorized();
        var data = _store.Snapshot();
        var challenges = data.Challenges.OrderByDescending(item => item.CreatedAt)
            .Select(challenge =>
            {
                var original = data.Games.Single(game => game.Id == challenge.GameId);
                var scores = data.Games.Where(game => game.ChallengeId == challenge.Id)
                    .Append(original)
                    .GroupBy(game => game.UserId)
                    .Select(group => new { name = UserName(group.Key), score = group.Max(game => game.Score) })
                    .OrderByDescending(item => item.score)
                    .ThenBy(item => item.name, StringComparer.OrdinalIgnoreCase);
                return new
                {
                    id = challenge.Id,
                    creator = UserName(original.UserId),
                    creatorScore = original.Score,
                    rounds = original.TrackIds.Length,
                    createdAt = challenge.CreatedAt,
                    scores,
                };
            });
        return Ok(challenges);
    }

    [HttpGet("challenges/{challengeId:guid}")]
    public IActionResult GetChallenge(Guid challengeId)
    {
        if (!TryGetUserId(out var userId)) return Unauthorized();
        var data = _store.Snapshot();
        var challenge = data.Challenges.FirstOrDefault(item => item.Id == challengeId);
        var original = data.Games.FirstOrDefault(game => game.Id == challenge?.GameId);
        if (original is null) return NotFound();
        if (!CanAccessTracks(userId, original.TrackIds)) return Forbid();
        return Ok(new
        {
            challengeId,
            trackIds = original.TrackIds,
            guessingSeconds = original.GuessingSeconds,
            revealSeconds = original.RevealSeconds,
            songYearMode = original.SongYearMode,
        });
    }

    private bool CanAccessTracks(Guid userId, IEnumerable<Guid> trackIds) =>
        trackIds.Distinct().All(id => _library.GetItemById<Audio>(id, userId) is not null);

    private string UserName(Guid userId) => _users.GetUserById(userId)?.Username ?? "Deleted user";

    private bool TryGetUserId(out Guid userId)
    {
        var value = User.Claims.FirstOrDefault(claim =>
            string.Equals(claim.Type, "Jellyfin-UserId", StringComparison.OrdinalIgnoreCase))?.Value;
        return Guid.TryParse(value, out userId) && userId != Guid.Empty;
    }
}

public sealed record SaveGameRequest(
    Guid Id,
    Guid[] TrackIds,
    int Score,
    int GuessingSeconds,
    int RevealSeconds,
    bool SongYearMode,
    Guid? ChallengeId);
