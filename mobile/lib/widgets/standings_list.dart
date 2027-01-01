import 'package:flutter/material.dart';
import '../services/api_service.dart';

class StandingsList extends StatelessWidget {
  final List<Standing> standings;

  const StandingsList({super.key, required this.standings});

  @override
  Widget build(BuildContext context) {
    if (standings.isEmpty) {
      return const Center(child: Text('No standings available'));
    }

    return ListView.builder(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: standings.length,
      itemBuilder: (context, i) {
        final s = standings[i];
        final isTop = s.rank <= 3;
        return Container(
          margin: const EdgeInsets.only(bottom: 8),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(
            color: const Color(0xFF1E293B),
            borderRadius: BorderRadius.circular(14),
            border: isTop
                ? Border.all(color: const Color(0xFFFBBF24).withOpacity(0.35))
                : null,
          ),
          child: Row(
            children: [
              SizedBox(
                width: 28,
                child: Text(
                  '${s.rank}',
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: isTop ? const Color(0xFFFBBF24) : Colors.white54,
                  ),
                ),
              ),
              Expanded(
                child: Text(
                  s.team,
                  style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              Text(
                '${s.wins}-${s.losses}',
                style: const TextStyle(color: Colors.white70, fontSize: 14),
              ),
              const SizedBox(width: 12),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: const Color(0xFF3B82F6).withOpacity(0.15),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  s.winPct.toStringAsFixed(3),
                  style: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: Color(0xFF93C5FD),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
