import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/api_service.dart';
import '../widgets/prediction_card.dart';
import '../widgets/standings_list.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<ApiService>().loadAll();
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _showProps(BuildContext context, Prediction p) async {
    final api = context.read<ApiService>();
    showModalBottomSheet(
      context: context,
      backgroundColor: const Color(0xFF0F172A),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => FutureBuilder<List<PlayerPropsEntry>>(
        future: api.loadProps(p.gameId),
        builder: (context, snap) {
          final players = snap.data ?? [];
          return ListView(
            padding: const EdgeInsets.all(20),
            shrinkWrap: true,
            children: [
              Text(
                '🎯 Player Props — ${p.awayTeam.split(' ').last} @ ${p.homeTeam.split(' ').last}',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 6),
              const Text('Tap a pick for season-avg vs line. Over/Under model.',
                  style: TextStyle(fontSize: 12, color: Colors.white54)),
              const SizedBox(height: 12),
              if (snap.connectionState == ConnectionState.waiting)
                const Padding(
                  padding: EdgeInsets.all(32),
                  child: Center(child: CircularProgressIndicator()),
                )
              else if (players.isEmpty)
                const Padding(
                  padding: EdgeInsets.all(24),
                  child: Text('No prop data yet — needs backend live + season stats.',
                      style: TextStyle(color: Colors.white60)),
                )
              else
                for (final e in players)
                  Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: const Color(0xFF1E293B),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(e.player,
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                        Text('${e.team} • ${e.gamesPlayed} games',
                            style: const TextStyle(fontSize: 11, color: Colors.white54)),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final pr in e.props)
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                decoration: BoxDecoration(
                                  color: pr.pick == 'OVER'
                                      ? const Color(0xFF052E16)
                                      : const Color(0xFF450A0A),
                                  borderRadius: BorderRadius.circular(8),
                                ),
                                child: Text(
                                  '${pr.pick} ${pr.line} ${pr.stat} (${pr.seasonAvg} avg) • ${(pr.confidence * 100).toStringAsFixed(0)}%',
                                  style: TextStyle(
                                    fontSize: 12,
                                    color: pr.pick == 'OVER'
                                        ? const Color(0xFF4ADE80)
                                        : const Color(0xFFF87171),
                                  ),
                                ),
                              ),
                          ],
                        ),
                      ],
                    ),
                  ),
            ],
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiService>();

    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            // Header
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 8),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      gradient: const LinearGradient(
                        colors: [Color(0xFF3B82F6), Color(0xFF1D4ED8)],
                      ),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: const Icon(Icons.sports_basketball, color: Colors.white, size: 28),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'AI Sports Predictor',
                          style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                fontWeight: FontWeight.bold,
                                letterSpacing: -0.5,
                              ),
                        ),
                        Text(
                          '${api.sport.toUpperCase()} • Live Model • Spreads & Props',
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                color: Colors.white60,
                              ),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    onPressed: api.loading ? null : () => api.loadAll(),
                    icon: api.loading
                        ? const SizedBox(
                            width: 22,
                            height: 22,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.refresh_rounded),
                  ),
                ],
              ),
            ),

            // Sport chips
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20),
              child: Row(
                children: [
                  for (final s in const [('nba', '🏀 NBA'), ('nfl', '🏈 NFL'), ('mlb', '⚾ MLB')])
                    Expanded(
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 4),
                        child: ChoiceChip(
                          label: Center(child: Text(s.$2, style: const TextStyle(fontSize: 13))),
                          selected: api.sport == s.$1,
                          onSelected: (_) => api.setSport(s.$1),
                          showCheckmark: false,
                          labelPadding: EdgeInsets.zero,
                          visualDensity: VisualDensity.compact,
                        ),
                      ),
                    ),
                ],
              ),
            ),

            // Tabs
            Container(
              margin: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
              decoration: BoxDecoration(
                color: const Color(0xFF1E293B),
                borderRadius: BorderRadius.circular(12),
              ),
              child: TabBar(
                controller: _tabController,
                indicator: BoxDecoration(
                  color: const Color(0xFF3B82F6),
                  borderRadius: BorderRadius.circular(10),
                ),
                indicatorSize: TabBarIndicatorSize.tab,
                dividerColor: Colors.transparent,
                labelColor: Colors.white,
                unselectedLabelColor: Colors.white60,
                tabs: const [
                  Tab(text: 'Predictions'),
                  Tab(text: 'Standings'),
                ],
              ),
            ),

            // Content
            Expanded(
              child: api.loading && api.predictions.isEmpty
                  ? const Center(child: CircularProgressIndicator())
                  : TabBarView(
                      controller: _tabController,
                      children: [
                        // Predictions tab
                        RefreshIndicator(
                          onRefresh: () => api.loadAll(),
                          child: api.predictions.isEmpty
                              ? const Center(child: Text('No upcoming games found'))
                              : ListView.builder(
                                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                                  itemCount: api.predictions.length,
                                  itemBuilder: (context, i) =>
                                      PredictionCard(
                                        prediction: api.predictions[i],
                                        onTap: api.sport == 'nba'
                                            ? () => _showProps(context, api.predictions[i])
                                            : null,
                                      ),
                                ),
                        ),
                        // Standings tab
                        RefreshIndicator(
                          onRefresh: () => api.loadAll(),
                          child: StandingsList(standings: api.standings),
                        ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
