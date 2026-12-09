using System.Text.Json;

namespace JellyBlindTest.Services;

public sealed class GameStore
{
    private readonly object _lock = new();
    private readonly string _path;
    private GameData _data;

    public GameStore()
        : this(Plugin.Instance?.DataFolderPath
            ?? throw new InvalidOperationException("Blind Test plugin data directory is unavailable."))
    {
    }

    private GameStore(string directory)
    {
        Directory.CreateDirectory(directory);
        _path = Path.Combine(directory, "games.json");
        _data = File.Exists(_path)
            ? JsonSerializer.Deserialize<GameData>(File.ReadAllText(_path))
                ?? throw new InvalidDataException("Blind Test game data is invalid.")
            : new GameData();
    }

    public GameData Snapshot()
    {
        lock (_lock)
        {
            return new GameData { Games = _data.Games.ToList(), Challenges = _data.Challenges.ToList() };
        }
    }

    public bool AddGame(GameRecord game)
    {
        lock (_lock)
        {
            var existing = _data.Games.FirstOrDefault(item => item.Id == game.Id);
            if (existing is not null)
            {
                return existing.UserId == game.UserId
                    && existing.Score == game.Score
                    && existing.GuessingSeconds == game.GuessingSeconds
                    && existing.RevealSeconds == game.RevealSeconds
                    && existing.SongYearMode == game.SongYearMode
                    && existing.ChallengeId == game.ChallengeId
                    && existing.TrackIds.SequenceEqual(game.TrackIds);
            }

            var next = new GameData { Games = [.. _data.Games, game], Challenges = _data.Challenges.ToList() };
            Save(next);
            return true;
        }
    }

    public ChallengeRecord? AddChallenge(Guid gameId, Guid userId)
    {
        lock (_lock)
        {
            if (!_data.Games.Any(game => game.Id == gameId && game.UserId == userId)) return null;
            var existing = _data.Challenges.FirstOrDefault(challenge => challenge.GameId == gameId);
            if (existing is not null) return existing;

            var challenge = new ChallengeRecord(Guid.NewGuid(), gameId, DateTimeOffset.UtcNow);
            var next = new GameData { Games = _data.Games.ToList(), Challenges = [.. _data.Challenges, challenge] };
            Save(next);
            return challenge;
        }
    }

    private void Save(GameData data)
    {
        var temporaryPath = _path + ".tmp";
        using (var stream = File.Create(temporaryPath))
        {
            JsonSerializer.Serialize(stream, data);
            stream.Flush(flushToDisk: true);
        }
        File.Move(temporaryPath, _path, overwrite: true);
        _data = data;
    }
}

public sealed class GameData
{
    public List<GameRecord> Games { get; set; } = [];
    public List<ChallengeRecord> Challenges { get; set; } = [];
}

public sealed record GameRecord(
    Guid Id,
    Guid UserId,
    Guid[] TrackIds,
    int Score,
    int GuessingSeconds,
    int RevealSeconds,
    bool SongYearMode,
    Guid? ChallengeId,
    DateTimeOffset CompletedAt);

public sealed record ChallengeRecord(Guid Id, Guid GameId, DateTimeOffset CreatedAt);
