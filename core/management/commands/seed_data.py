from django.core.management.base import BaseCommand
from core.models import Service, FAQ


class Command(BaseCommand):
    help = '初期データを投入する'

    def handle(self, *args, **options):
        # Services
        services = [
            {'name': '丈詰め（裾上げ）', 'description': 'ドレスの裾を短くお直しします。ビジュー付きでも対応可能。', 'price': 3000, 'sort_order': 1},
            {'name': 'サイズ直し（詰め）', 'description': 'ウエスト・バスト・ヒップの詰め。体型に合わせてフィットさせます。', 'price': 4000, 'sort_order': 2},
            {'name': 'サイズ直し（出し）', 'description': 'ウエスト・バスト・ヒップを出します。※生地の余裕による', 'price': 4500, 'sort_order': 3},
            {'name': '肩紐調整', 'description': '肩紐の長さ調整・付け替え。ずれ落ち防止にも。', 'price': 2000, 'sort_order': 4},
            {'name': 'ファスナー交換', 'description': '壊れたファスナーの交換修理。', 'price': 3500, 'sort_order': 5},
            {'name': 'ビジュー・装飾修理', 'description': '取れたビジューやスパンコールの付け直し。', 'price': 2500, 'sort_order': 6},
            {'name': 'ほつれ・破れ修理', 'description': 'レースのほつれや生地の破れを修理します。', 'price': 2000, 'sort_order': 7},
            {'name': 'スリット調整', 'description': 'スリットの深さを調整します（長くする・短くする）。', 'price': 3000, 'sort_order': 8},
        ]

        for s in services:
            Service.objects.get_or_create(name=s['name'], defaults=s)

        self.stdout.write(self.style.SUCCESS(f'{Service.objects.count()} 件のサービスを登録しました'))

        # FAQs
        faqs = [
            {'question': 'どのくらいで届きますか？', 'answer': 'ドレス到着後、通常5〜10営業日程度でお直しが完了し返送いたします。お急ぎの場合は事前にご相談ください。', 'sort_order': 1},
            {'question': 'どうやって送ればいいですか？', 'answer': 'ご注文後にお送りする確認メールに、発送先住所を記載しております。お客様ご負担の元払いにてお送りください。宅配便、ゆうパックなどお好きな方法でお送りいただけます。', 'sort_order': 2},
            {'question': 'クレジットカードを持っていないのですが…', 'answer': 'PayPayまたは銀行振込でのお支払いが可能です。お支払い方法はご依頼フォームで選択いただけます。', 'sort_order': 3},
            {'question': 'ドレス以外のお直しもできますか？', 'answer': 'キャバドレスに関連するものであれば対応可能です。ボレロ、ショールなども承っております。詳しくはお問い合わせください。', 'sort_order': 4},
            {'question': '返送料はかかりますか？', 'answer': '返送料はお直し料金に含まれておりますので、追加のご負担はございません。メール便にてお届けいたします。', 'sort_order': 5},
            {'question': '2着以上まとめて依頼できますか？', 'answer': 'はい、もちろんです！2着以上のご依頼で送料が無料になりますので、まとめてのご依頼がお得です。', 'sort_order': 6},
            {'question': 'キャンセルはできますか？', 'answer': 'お直し作業に入る前であればキャンセル可能です。作業開始後のキャンセル・返金はお受けできませんのでご了承ください。', 'sort_order': 7},
        ]

        for f in faqs:
            FAQ.objects.get_or_create(question=f['question'], defaults=f)

        self.stdout.write(self.style.SUCCESS(f'{FAQ.objects.count()} 件のFAQを登録しました'))
