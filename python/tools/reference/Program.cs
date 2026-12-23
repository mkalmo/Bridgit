// Dumps what the C# bidder does with each deal, one JSON line per deal.
//
// Input (stdin), one JSON object per line:
//     {"id": "...", "deal": "N:...", "vulnerable": "None", "auction": "1C Pass"}
// "auction" is optional. Without it the bidder bids the whole deal. With it the
// given calls are replayed, and the bidder's suggestion is recorded at every step.
//
// With the arguments "pbn <directory>" the input is every game in every .pbn file.
//
// Private state is read by reflection so the C# library stays unchanged.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.Encodings.Web;
using System.Text.Json;
using BridgeBidding;

internal static class Program
{
    private static readonly Direction[] Directions = { Direction.N, Direction.E, Direction.S, Direction.W };

    private static readonly JsonSerializerOptions Json = new JsonSerializerOptions
    {
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping
    };

    private static int Main(string[] args)
    {
        Console.Out.NewLine = "\n";
        if (args.Length == 2 && args[0] == "pbn")
        {
            DumpPbn(args[1]);
            return 0;
        }
        if (args.Length != 0)
        {
            Console.Error.WriteLine("usage: reference [pbn <directory>]");
            return 2;
        }
        string line;
        while ((line = Console.In.ReadLine()) != null)
        {
            if (line.Trim().Length == 0) continue;
            var input = JsonDocument.Parse(line).RootElement;
            string auction = input.TryGetProperty("auction", out var a) ? a.GetString() : null;
            var record = new Dictionary<string, object>
            {
                ["id"] = input.GetProperty("id").GetString(),
                ["deal"] = input.GetProperty("deal").GetString(),
                ["vulnerable"] = input.GetProperty("vulnerable").GetString()
            };
            Dump(record, auction);
        }
        return 0;
    }

    private static void DumpPbn(string root)
    {
        var files = Directory.GetFiles(root, "*.pbn").OrderBy(f => f, StringComparer.Ordinal);
        foreach (var file in files)
        {
            var name = Path.GetFileName(file);
            List<Game> games;
            try
            {
                games = BridgeBidding.PBN.FromString.ParseGames(File.ReadAllText(file));
            }
            catch (Exception e)
            {
                Write(new Dictionary<string, object> { ["id"] = name, ["error"] = Describe(e) });
                continue;
            }
            for (int i = 0; i < games.Count; i++)
            {
                var game = games[i];
                var record = new Dictionary<string, object>
                {
                    ["id"] = $"{name}#{i + 1}",
                    ["event"] = game.Event,
                    ["board"] = game.Board,
                    ["deal"] = game.Deal.ToString(),
                    ["vulnerable"] = game.Vulnerable.ToString()
                };
                Dump(record, string.Join(" ", game.Auction.Calls.Select(c => c.ToString())));
            }
        }
    }

    // auction == null means the bidder chooses every call itself.
    private static void Dump(Dictionary<string, object> record, string auction)
    {
        if (auction != null) record["auction"] = auction;
        var steps = new List<object>();
        try
        {
            var game = Game.Parse((string)record["deal"], (string)record["vulnerable"]);
            var state = new BiddingState(game);
            record["hands"] = Directions.ToDictionary(
                d => d.ToString(),
                d => Summary((HandSummary)Field(state.Positions[d], "_privateHandSummary")));
            record["steps"] = steps;
            var given = auction?.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
            for (int i = 0; given == null ? !state.Contract.AuctionComplete : i < given.Length; i++)
            {
                steps.Add(Step(state, given == null ? null : Call.Parse(given[i])));
            }
            // With a given auction, also record the suggestion for the next position.
            if (given != null && !state.Contract.AuctionComplete && state.NextToAct.HasHand)
            {
                steps.Add(Step(state, null, make: false));
            }
        }
        catch (Exception e)
        {
            record["error"] = Describe(e);
        }
        Write(record);
    }

    private static Dictionary<string, object> Step(BiddingState state, Call forced, bool make = true)
    {
        var position = state.NextToAct;
        var choices = state.GetCallChoices();
        var step = new Dictionary<string, object>
        {
            ["seat"] = position.Direction.ToString(),
            // The log is taken before any fallback re-evaluates the choices.
            ["rules"] = choices.BidRuleLog.Select(Rule).ToList()
        };

        // The same choice of call as BridgeBidder.SuggestCall and the bridgit command line.
        CallDetails suggested = null;
        if (position.HasHand)
        {
            suggested = choices.BestCall;
            if (suggested == null)
            {
                step["fallback"] = true;
                if (forced == null)
                {
                    choices = state.DEBUG_ReEvaluateCallChoices();
                    suggested = choices.BestCall;
                }
                if (suggested == null)
                {
                    if (!choices.ContainsKey(Call.Pass)) choices.AddPassRule();
                    suggested = choices[Call.Pass];
                }
            }
            step["suggested"] = suggested.Call.ToString();
        }

        var made = forced == null ? suggested : null;
        var call = forced ?? suggested.Call;
        step["call"] = make ? call.ToString() : null;

        var shown = made ?? (choices.ContainsKey(call) ? choices[call] : null);
        if (shown != null)
        {
            step["annotations"] = shown.Annotations.Select(a => $"{a.Type}: {a.Text}").ToList();
            step["descriptions"] = shown.GetCallDescriptions().Select(d => string.Join(", ", d)).ToList();
        }

        if (!make) return step;

        if (made != null) state.MakeCall(made);
        else state.MakeCall(call);

        step["public"] = Directions.ToDictionary(d => d.ToString(), d => Summary(state.Positions[d].PublicHandSummary));
        step["pairs"] = new Dictionary<string, object>
        {
            ["NS"] = PairInfo(state.Positions[Direction.N].PairState),
            ["EW"] = PairInfo(state.Positions[Direction.E].PairState)
        };
        return step;
    }

    private static Dictionary<string, object> Rule(PositionCalls.LogEntry entry)
    {
        var rule = new Dictionary<string, object>
        {
            ["call"] = entry.BidRule.Call.ToString(),
            ["outcome"] = entry.Action.ToString()
        };
        var id = LogID.GetID(entry.BidRule);
        if (id != null) rule["id"] = id;
        if (entry.FailingConstraints != null && entry.FailingConstraints.Count > 0)
        {
            rule["failing"] = entry.FailingConstraints.Select(c => c.GetType().Name).ToList();
        }
        return rule;
    }

    private static Dictionary<string, object> PairInfo(PairState pair)
    {
        var forced = (PositionState)Field(pair, "_forcedPosition");
        return new Dictionary<string, object>
        {
            ["forced_to_game"] = pair.ForcedToGame,
            ["trump"] = pair.TrumpSuit?.ToString(),
            ["shown"] = pair.ShownSuits.OrderBy(s => s)
                .ToDictionary(s => s.ToString(), s => pair.FirstToShow(s).Direction.ToString()),
            ["last_shown"] = pair.LastShownSuit?.ToString(),
            ["forced"] = forced == null ? null
                : new object[] { forced.Direction.ToString(), (int)Field(pair, "_forcedThroughRound") }
        };
    }

    // Unknown values are left out, so an empty object means "nothing known".
    private static Dictionary<string, object> Summary(HandSummary hs)
    {
        if (hs == null) return null;
        var result = new Dictionary<string, object>();
        Add(result, "points", hs.Points);
        Add(result, "hcp", hs.HighCardPoints);
        Add(result, "starting", hs.StartingPoints);
        Add(result, "nt_long", hs.NoTrumpLongHandPoints);
        Add(result, "nt_dummy", hs.NoTrumpDummyPoints);
        Add(result, "losers", hs.Losers);
        Add(result, "balanced", hs.IsBalanced);
        Add(result, "flat", hs.IsFlat);
        Add(result, "aces", hs.CountAces);
        Add(result, "kings", hs.CountKings);
        foreach (var suit in Card.Suits)
        {
            var s = hs.Suits[suit];
            var values = new Dictionary<string, object>();
            Add(values, "shape", s.Shape);
            Add(values, "dummy", s.DummyPoints);
            Add(values, "long", s.LongHandPoints);
            Add(values, "quality", s.Quality == null ? ((int, int)?)null
                : ((int)s.Quality.Value.Min, (int)s.Quality.Value.Max));
            Add(values, "rule_of_9", s.RuleOf9Points);
            Add(values, "losers", s.Losers);
            Add(values, "key_cards", s.KeyCards);
            Add(values, "queen", s.HaveQueen);
            Add(values, "stopped", s.Stopped);
            Add(values, "first_control", s.FirstRoundControl);
            Add(values, "second_control", s.SecondRoundControl);
            if (values.Count > 0) result[suit.ToString()] = values;
        }
        return result;
    }

    private static void Add(Dictionary<string, object> to, string key, (int Min, int Max)? range)
    {
        if (range != null) to[key] = new[] { range.Value.Min, range.Value.Max };
    }

    private static void Add(Dictionary<string, object> to, string key, HashSet<int> set)
    {
        if (set != null) to[key] = set.OrderBy(x => x).ToList();
    }

    private static void Add(Dictionary<string, object> to, string key, bool? value)
    {
        if (value != null) to[key] = value.Value;
    }

    private static void Add(Dictionary<string, object> to, string key, int? value)
    {
        if (value != null) to[key] = value.Value;
    }

    private static object Field(object target, string name)
    {
        var field = target.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic)
            ?? throw new MissingFieldException(target.GetType().Name, name);
        return field.GetValue(target);
    }

    private static string Describe(Exception e) => $"{e.GetType().Name}: {e.Message}";

    private static void Write(object record) => Console.WriteLine(JsonSerializer.Serialize(record, Json));
}
