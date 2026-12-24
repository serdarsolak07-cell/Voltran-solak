cd /media/s/PROJELER/Voltran/ortak-hafiza
chmod +x uyku.sh panel-tailscale.sh
export PYTHONHOME= PYTHONPATH=
unset PYTHONHOME PYTHONPATH
echo "== gomule"; python3 hafiza.py gomule
echo "== istatistik"; python3 hafiza.py istatistik
echo "== ara anlam (farkli kelimeler)"; python3 hafiza.py ara "sistem gece dinlenirken bilgileri duzenlesin" | head -60
echo "== uyku kuru"; ./uyku.sh
echo "== uyku uygula (motor yok)"; ./uyku.sh --uygula | head -20
