manage_test_cron:
  file.managed:
    - name: /etc/cron.d/test_cron
    - user: root
    - group: root
    - mode: '0644'
    - contents: |
        SHELL=/bin/bash
        PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

        */5 * * * * root /usr/bin/date --iso-8601=seconds >> /tmp/runtime.txt 2>&1
