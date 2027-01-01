import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

class Prediction {
  final String gameId;
  final String homeTeam;
  final String awayTeam;
  final double homeWinProb;
  final double awayWinProb;
  final String predictedWinner;
  final double confidence;
  final String homeRecord;
  final String awayRecord;
  final String status;

  Prediction({
    required this.gameId,
    required this.homeTeam,
    required this.awayTeam,
    required this.homeWinProb,
    required this.awayWinProb,
    required this.predictedWinner,
    required this.confidence,
    required this.homeRecord,
    required this.awayRecord,
    required this.status,
  });

  factory Prediction.fromJson(Map<String, dynamic> j) => Prediction(
        gameId: j['game_id'] ?? '',
        homeTeam: j['home_team'] ?? 'Home',
        awayTeam: j['away_team'] ?? 'Away',
        homeWinProb: (j['home_win_prob'] ?? 0.5).toDouble(),
        awayWinProb: (j['away_win_prob'] ?? 0.5).toDouble(),
        predictedWinner: j['predicted_winner'] ?? '',
        confidence: (j['confidence'] ?? 0.0).toDouble(),
        homeRecord: j['home_record'] ?? 'N/A',
        awayRecord: j['away_record'] ?? 'N/A',
        status: j['status'] ?? 'Scheduled',
      );
}

class Standing {
  final String team;
  final int wins;
  final int losses;
  final double winPct;
  final String conference;
  final int rank;

  Standing({
    required this.team,
    required this.wins,
    required this.losses,
    required this.winPct,
    required this.conference,
    required this.rank,
  });

  factory Standing.fromJson(Map<String, dynamic> j) => Standing(
        team: j['team'] ?? '',
        wins: j['wins'] ?? 0,
        losses: j['losses'] ?? 0,
        winPct: (j['win_pct'] ?? 0.0).toDouble(),
        conference: j['conference'] ?? '',
        rank: j['rank'] ?? 0,
      );
}

class ApiService extends ChangeNotifier {
  // Change this to your deployed backend URL later.
  // For local testing use a tunnel or your machine IP.
  static const String baseUrl = 'https://ai-sports-predictor.onrender.com'; // placeholder
  // For pure offline demo we also ship mock data.

  List<Prediction> predictions = [];
  List<Standing> standings = [];
  bool loading = false;
  String? error;

  Future<void> loadAll() async {
    loading = true;
    error = null;
    notifyListeners();

    try {
      // Try real backend first
      final predRes = await http
          .get(Uri.parse('$baseUrl/predict/upcoming?days=3'))
          .timeout(const Duration(seconds: 8));
      final standRes = await http
          .get(Uri.parse('$baseUrl/standings'))
          .timeout(const Duration(seconds: 8));

      if (predRes.statusCode == 200) {
        final list = jsonDecode(predRes.body) as List;
        predictions = list.map((e) => Prediction.fromJson(e)).toList();
      }
      if (standRes.statusCode == 200) {
        final list = jsonDecode(standRes.body) as List;
        standings = list.map((e) => Standing.fromJson(e)).toList();
      }
    } catch (e) {
      // Fallback to rich mock data so the APK always works offline
      debugPrint('Backend unreachable, using mock data: $e');
      _loadMockData();
    }

    loading = false;
    notifyListeners();
  }

  void _loadMockData() {
    standings = [
      Standing(team: 'San Antonio Spurs', wins: 30, losses: 6, winPct: 0.833, conference: 'West', rank: 1),
      Standing(team: 'Los Angeles Lakers', wins: 26, losses: 8, winPct: 0.765, conference: 'West', rank: 2),
      Standing(team: 'Boston Celtics', wins: 25, losses: 8, winPct: 0.758, conference: 'East', rank: 3),
      Standing(team: 'Houston Rockets', wins: 22, losses: 11, winPct: 0.667, conference: 'West', rank: 4),
      Standing(team: 'Philadelphia 76ers', wins: 22, losses: 12, winPct: 0.647, conference: 'East', rank: 5),
      Standing(team: 'Oklahoma City Thunder', wins: 21, losses: 12, winPct: 0.636, conference: 'West', rank: 6),
      Standing(team: 'Denver Nuggets', wins: 20, losses: 13, winPct: 0.606, conference: 'West', rank: 7),
      Standing(team: 'New York Knicks', wins: 19, losses: 14, winPct: 0.576, conference: 'East', rank: 8),
    ];

    predictions = [
      Prediction(
        gameId: 'mock1',
        homeTeam: 'Los Angeles Lakers',
        awayTeam: 'Boston Celtics',
        homeWinProb: 0.54,
        awayWinProb: 0.46,
        predictedWinner: 'Los Angeles Lakers',
        confidence: 0.08,
        homeRecord: '26-8',
        awayRecord: '25-8',
        status: 'Scheduled',
      ),
      Prediction(
        gameId: 'mock2',
        homeTeam: 'San Antonio Spurs',
        awayTeam: 'Denver Nuggets',
        homeWinProb: 0.68,
        awayWinProb: 0.32,
        predictedWinner: 'San Antonio Spurs',
        confidence: 0.36,
        homeRecord: '30-6',
        awayRecord: '20-13',
        status: 'Scheduled',
      ),
      Prediction(
        gameId: 'mock3',
        homeTeam: 'Philadelphia 76ers',
        awayTeam: 'New York Knicks',
        homeWinProb: 0.57,
        awayWinProb: 0.43,
        predictedWinner: 'Philadelphia 76ers',
        confidence: 0.14,
        homeRecord: '22-12',
        awayRecord: '19-14',
        status: 'Scheduled',
      ),
      Prediction(
        gameId: 'mock4',
        homeTeam: 'Houston Rockets',
        awayTeam: 'Oklahoma City Thunder',
        homeWinProb: 0.51,
        awayWinProb: 0.49,
        predictedWinner: 'Houston Rockets',
        confidence: 0.02,
        homeRecord: '22-11',
        awayRecord: '21-12',
        status: 'Scheduled',
      ),
    ];
  }
}
