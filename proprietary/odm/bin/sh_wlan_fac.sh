#!/vendor/bin/sh

# C2_sh_wlan_fac.sh

PATH=/vendor/bin:$PATH
DriverParams=/sys/module/sh_wlan_factory/parameters

# Load MAC Address
SmemMacFile=$DriverParams/wlanmac_from_smem
WcnssMacFile=/mnt/vendor/persist/wlan_mac.bin

if [ -r $SmemMacFile ]; then
  read MacAddress < $SmemMacFile
  log -p i -t ShWlanFac "MAC address from Smem: $MacAddress"
  CONTENT="Intf0MacAddress=$MacAddress\nEND"

  if [ ! -f $WcnssMacFile ]; then
    log -p i -t ShWlanFac "$WcnssMacFile did not exist. Make new one!"
    echo $CONTENT > $WcnssMacFile
  else
    if echo $CONTENT | cmp -s - $WcnssMacFile ; then
      log -p d -t ShWlanFac "MAC address in $WcnssMacFile: $MacAddress"
    else
      log -p e -t ShWlanFac "$WcnssMacFile is broken. Remake new one!"
      echo $CONTENT > $WcnssMacFile
    fi
  fi
else
  log -p e -t ShWlanFac "$SmemMacFile does not found!"
fi


# Load Tx level
TxLevelFile=$DriverParams/nv_tx_level

if [ -r $TxLevelFile ]; then
  read TxLevel < $TxLevelFile

  case $TxLevel in
    2[HL]5[HL]_2[HL]5[HL]) # OK! Do nothing.
       log -p i -t ShWlanFac "TX Level from NV: $TxLevel"
       ;;
    *) log -p e -t ShWlanFac "TX Level from NV: $TxLevel, Invalid!"
       TxLevel=
       ;;
  esac
else
  log -p e -t ShWlanFac "$TxLevelFile does not found!"
fi

# Copy NV file to $NVDstFile
NVDstFile=/mnt/vendor/persist/bdwlan.bin

if [ "$TxLevel" = "" ]; then
  TxLevel=2H5H_2H5H
  log -p i -t ShWlanFac "Assume that Tx level is $TxLevel for safety."
fi

NVSrcFile=/odm/etc/wlan/bdwlan_${TxLevel}.bin

if [ ! -r $NVSrcFile ]; then
  log -p e -t ShWlanFac "$NVSrcFile does not found!"
  exit 1
fi

if [ -f $NVDstFile ]; then
  if cmp -s $NVSrcFile $NVDstFile; then
    log -p i -t ShWlanFac "The src/dst NV files are the same. Not copy."
    exit 0
  fi
  log -p e -t ShWlanFac "$NVDstFile is exist, but different from $NVSrcFile!"
fi

log -p i -t ShWlanFac "Copy $NVSrcFile to $NVDstFile."
cp -af $NVSrcFile $NVDstFile
chown system:system $NVDstFile
