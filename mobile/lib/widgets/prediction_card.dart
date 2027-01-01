import 'package:flutter/material.dart';
import '../services/api_service.dart';

class PredictionCard extends StatelessWidget {
  final Prediction prediction;
  final VoidCallback? onTap;

  const PredictionCard({super.key, required this.prediction, this.onTap});

  @override
  Widget build(BuildContext context) {
    final isHomeFavored = prediction.homeWinProb >= prediction.awayWinProb;
    final favProb = isHomeFavored ? prediction.homeWinProb : prediction.awayWinProb;

    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      decoration: BoxDecoration(
        color: const Color(0xFF1E293B),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: Colors.white.withOpacity(0.06)),
      ),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(18),
        child: Column(
        children: [
          // Status bar
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.03),
              borderRadius: const BorderRadius.vertical(top: Radius.circular(18)),
            ),
            child: Row(
              children: [
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(
                    color: prediction.status.toLowerCase().contains('final')
                        ? Colors.grey
                        : const Color(0xFF22C55E),
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 8),
                Text(
                  prediction.status,
                  style: const TextStyle(fontSize: 12, color: Colors.white70),
                ),
                const Spacer(),
                Text(
                  'Confidence ${(prediction.confidence * 100).toStringAsFixed(0)}%',
                  style: const TextStyle(fontSize: 12, color: Colors.white54),
                ),
              ],
            ),
          ),

          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                // Teams row
                Row(
                  children: [
                    Expanded(
                      child: _TeamBlock(
                        name: prediction.awayTeam,
                        record: prediction.awayRecord,
                        isWinner: prediction.predictedWinner == prediction.awayTeam,
                        align: TextAlign.left,
                      ),
                    ),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 8),
                      child: Text(
                        'VS',
                        style: TextStyle(
                          color: Colors.white38,
                          fontWeight: FontWeight.w600,
                          fontSize: 13,
                        ),
                      ),
                    ),
                    Expanded(
                      child: _TeamBlock(
                        name: prediction.homeTeam,
                        record: prediction.homeRecord,
                        isWinner: prediction.predictedWinner == prediction.homeTeam,
                        align: TextAlign.right,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 18),

                // Probability bar
                ClipRRect(
                  borderRadius: BorderRadius.circular(6),
                  child: SizedBox(
                    height: 10,
                    child: Row(
                      children: [
                        Expanded(
                          flex: (prediction.awayWinProb * 1000).round(),
                          child: Container(color: const Color(0xFF6366F1)),
                        ),
                        Expanded(
                          flex: (prediction.homeWinProb * 1000).round(),
                          child: Container(color: const Color(0xFF3B82F6)),
                        ),
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 10),

                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      '${(prediction.awayWinProb * 100).toStringAsFixed(0)}%',
                      style: const TextStyle(
                        fontWeight: FontWeight.w600,
                        color: Color(0xFFA5B4FC),
                      ),
                    ),
                    Text(
                      'Predicted: ${prediction.predictedWinner.split(' ').last}',
                      style: TextStyle(
                        fontSize: 13,
                        fontWeight: FontWeight.w600,
                        color: favProb > 0.58
                            ? const Color(0xFFFBBF24)
                            : Colors.white70,
                      ),
                    ),
                    Text(
                      '${(prediction.homeWinProb * 100).toStringAsFixed(0)}%',
                      style: const TextStyle(
                        fontWeight: FontWeight.w600,
                        color: Color(0xFF93C5FD),
                      ),
                    ),
                  ],
                ),

                // Markets row (handicap + total)
                if (prediction.spreadPick != null || prediction.totalPick != null) ...[
                  const SizedBox(height: 14),
                  Row(
                    children: [
                      if (prediction.spreadPick != null)
                        Expanded(
                          child: Container(
                            padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 10),
                            decoration: BoxDecoration(
                              color: const Color(0xFF172554),
                              borderRadius: BorderRadius.circular(10),
                              border: Border.all(color: const Color(0xFF1D4ED8).withOpacity(0.4)),
                            ),
                            child: Column(
                              children: [
                                const Text('HANDICAP',
                                    style: TextStyle(fontSize: 10, color: Colors.white38, letterSpacing: 1)),
                                const SizedBox(height: 2),
                                Text(prediction.spreadPick!,
                                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: Color(0xFF93C5FD))),
                              ],
                            ),
                          ),
                        ),
                      if (prediction.spreadPick != null && prediction.totalPick != null)
                        const SizedBox(width: 8),
                      if (prediction.totalPick != null)
                        Expanded(
                          child: Container(
                            padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 10),
                            decoration: BoxDecoration(
                              color: prediction.totalPick == 'OVER'
                                  ? const Color(0xFF052E16)
                                  : const Color(0xFF450A0A),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: Column(
                              children: [
                                Text('TOTAL ${prediction.totalLine}',
                                    style: const TextStyle(fontSize: 10, color: Colors.white38, letterSpacing: 1)),
                                const SizedBox(height: 2),
                                Text(
                                  '${prediction.totalPick} ${prediction.totalLine} • proj ${prediction.projectedTotal.toStringAsFixed(1)}',
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: FontWeight.bold,
                                    color: prediction.totalPick == 'OVER'
                                        ? const Color(0xFF4ADE80)
                                        : const Color(0xFFF87171),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                    ],
                  ),
                ],
                if (onTap != null) ...[
                  const SizedBox(height: 8),
                  const Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(Icons.touch_app_rounded, size: 13, color: Colors.white30),
                      SizedBox(width: 4),
                      Text('Tap for player props', style: TextStyle(fontSize: 11, color: Colors.white30)),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
      ),
    );
  }
}

class _TeamBlock extends StatelessWidget {
  final String name;
  final String record;
  final bool isWinner;
  final TextAlign align;

  const _TeamBlock({
    required this.name,
    required this.record,
    required this.isWinner,
    required this.align,
  });

  @override
  Widget build(BuildContext context) {
    final short = name.split(' ').last;
    return Column(
      crossAxisAlignment:
          align == TextAlign.left ? CrossAxisAlignment.start : CrossAxisAlignment.end,
      children: [
        Text(
          short,
          textAlign: align,
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.bold,
            color: isWinner ? const Color(0xFFFBBF24) : Colors.white,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          record,
          style: const TextStyle(fontSize: 12, color: Colors.white54),
        ),
      ],
    );
  }
}
