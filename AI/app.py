import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from db import connect_db
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, confusion_matrix, ConfusionMatrixDisplay

st.set_page_config(page_title='FitnessCenter AI', layout='wide')
st.markdown('''<style>.stApp{background:#f6f8fc}.block-container{max-width:1150px;padding-top:2rem}[data-testid="stMetric"]{background:white;padding:18px;border-radius:12px;border:1px solid #e4e9f1}div.stButton>button[kind="primary"]{background:#2563eb;border:none;border-radius:9px}</style>''', unsafe_allow_html=True)

@st.cache_data(ttl=60)
def load_data():
    conn = connect_db()
    try:
        cursor = conn.cursor()
        def query(sql):
            cursor.execute(sql)
            return pd.DataFrame([tuple(r) for r in cursor.fetchall()], columns=[c[0] for c in cursor.description])
        monthly = query('''SELECT ai,tabys FROM dbo.ML_AilyqTabys WHERE ai<DATEFROMPARTS(YEAR(GETDATE()),MONTH(GETDATE()),1) ORDER BY ai''')
        features = query('''SELECT DATEFROMPARTS(YEAR(a.bastaluKuni),MONTH(a.bastaluKuni),1) AS ai, AVG(CAST(a.zhenildikPaiyzy AS FLOAT)) AS ortasha_zhenildik FROM dbo.Abonement a JOIN dbo.Paidalanushy p ON p.id=a.paidalanushy_id WHERE p.rol=N'Клиент' AND a.bastaluKuni IS NOT NULL GROUP BY YEAR(a.bastaluKuni),MONTH(a.bastaluKuni)''')
        clients = query('''SELECT a.id,a.paidalanushy_id AS client_id,p.aty AS client_name,a.turi AS abonement_turi,a.negizgiBaga AS baga,a.zhenildikPaiyzy,a.zhanartty,DATEDIFF(DAY,a.bastaluKuni,a.ayaqtaluKuni) AS uzaqtygy,COUNT(DISTINCT CASE WHEN s.qatysty=1 AND CAST(j.bastaluUaqyty AS DATE) BETWEEN a.bastaluKuni AND a.ayaqtaluKuni THEN s.id END) AS qatysu FROM dbo.Abonement a JOIN dbo.Paidalanushy p ON p.id=a.paidalanushy_id LEFT JOIN dbo.SabakkaJazylu s ON s.paidalanushy_id=a.paidalanushy_id LEFT JOIN dbo.JattyguSabagy j ON j.id=s.sabak_id WHERE p.rol=N'Клиент' AND a.zhanartty IS NOT NULL GROUP BY a.id,a.paidalanushy_id,p.aty,a.turi,a.negizgiBaga,a.zhenildikPaiyzy,a.zhanartty,a.bastaluKuni,a.ayaqtaluKuni''')
        return monthly, features, clients
    finally:
        conn.close()

try:
    monthly, features, df = load_data()
except Exception as e:
    st.error(f'SQL Server қатесі: {e}')
    st.stop()

st.title('FitnessCenter AI')
tab1, tab2 = st.tabs(['Сызықтық регрессия','Классификация'])

with tab1:
    st.subheader('Келесі айдағы табысты болжау')
    if monthly.empty:
        st.warning('Айлық табыс деректері жоқ.')
    else:
        monthly['ai'] = pd.to_datetime(monthly['ai'])
        monthly['tabys'] = pd.to_numeric(monthly['tabys'], errors='coerce')
        monthly = monthly.dropna(subset=['ai','tabys']).sort_values('ai').reset_index(drop=True)
        if features.empty:
            features = pd.DataFrame(columns=['ai','ortasha_zhenildik'])
        features['ai'] = pd.to_datetime(features['ai'])
        reg_extra = ['ortasha_zhenildik']
        for c in reg_extra:
            features[c] = pd.to_numeric(features[c], errors='coerce').fillna(0)
        monthly['aldyngy_ai'] = monthly['ai'] - pd.DateOffset(months=1)
        features = features.rename(columns={'ai':'aldyngy_ai'})
        monthly = monthly.merge(features,on='aldyngy_ai',how='left')
        monthly[reg_extra] = monthly[reg_extra].fillna(0)
        # Алдыңғы ай табысы: болашақ табысты болжағанда тек бұрын белгілі мән пайдаланылады.
        monthly['aldyngy_tabys'] = monthly['tabys'].shift(1)
        monthly = monthly.dropna(subset=['aldyngy_tabys']).reset_index(drop=True)
        reg_cols = ['aldyngy_tabys', 'ortasha_zhenildik']
        reg_names = {'aldyngy_tabys':'Алдыңғы айдағы табыс','ortasha_zhenildik':'Орташа жеңілдік'}
        if len(monthly)<10:
            st.warning('Регрессияға кемінде 10 ай қажет.')
        else:
            ntest = max(2,int(np.ceil(len(monthly)*.2)))
            train_reg,test_reg = monthly.iloc[:-ntest],monthly.iloc[-ntest:]
            reg_test = make_pipeline(StandardScaler(),LinearRegression())
            reg_test.fit(train_reg[reg_cols],train_reg['tabys'])
            reg_pred = reg_test.predict(test_reg[reg_cols])
            mae = mean_absolute_error(test_reg['tabys'],reg_pred)
            mse = mean_squared_error(test_reg['tabys'],reg_pred)
            r2 = r2_score(test_reg['tabys'],reg_pred)
            rmse = np.sqrt(mse)
            c1,c2,c3,c4 = st.columns(4)
            c1.metric('MAE',f'{mae:,.0f} ₸')
            c3.metric('RMSE',f'{rmse:,.0f} ₸')
            c4.metric('R²',f'{r2:.3f}')
            reg = make_pipeline(StandardScaler(),LinearRegression())
            reg.fit(monthly[reg_cols],monthly['tabys'])
            next_month = monthly['ai'].max()+pd.DateOffset(months=1)
            last = features.loc[features['aldyngy_ai']==monthly['ai'].max()]
            defaults = last.iloc[0] if not last.empty else pd.Series({c:0 for c in reg_extra})
            st.divider()
            st.subheader('Табыс параметрлері')
            c1,c2 = st.columns(2)
            previous_income = c1.number_input('Алдыңғы айдағы табыс (₸)', min_value=0.0, value=float(monthly['tabys'].iloc[-1]), step=1000.0)
            average_discount = c2.number_input('Алдыңғы айдағы орташа жеңілдік (%)',min_value=0.0,max_value=100.0,value=float(defaults['ortasha_zhenildik']))
            target_month = next_month
            input_data = pd.DataFrame([{'aldyngy_tabys':previous_income,'ortasha_zhenildik':average_discount}])
            raw_income = float(reg.predict(input_data)[0])
            predicted_income = max(0,raw_income)
            if st.button('Табысты болжау',type='primary'):
                st.success(f'{target_month:%m.%Y} айына болжанған табыс: {predicted_income:,.0f} ₸')
            # Барлық модельдер бірдей хронологиялық train/test бөлігімен бағаланады.
            def test_r2(columns):
                model = make_pipeline(StandardScaler(), LinearRegression())
                model.fit(train_reg[columns], train_reg['tabys'])
                prediction = model.predict(test_reg[columns])
                return r2_score(test_reg['tabys'], prediction)

            comparisons = [
                {'Модель': 'Тек алдыңғы айдағы табыс', 'R²': test_r2(['aldyngy_tabys'])},
                {'Модель': 'Тек орташа жеңілдік', 'R²': test_r2(['ortasha_zhenildik'])},
                {'Модель': 'Екі параметр бірге', 'R²': r2},
            ]
            st.subheader('Параметрлер бойынша R² салыстыру')
            st.dataframe(
                pd.DataFrame(comparisons).style.format({'R²': '{:.4f}'}),
                hide_index=True, use_container_width=True
            )

            # R² айырмасы = толық модель R² - параметрсіз модель R².
            effects = []
            for feature in reg_cols:
                without = test_r2([c for c in reg_cols if c != feature])
                effects.append({
                    'Параметр': reg_names[feature],
                    'Параметрсіз R²': without,
                    'R² төмендеуі': r2 - without
                })
            effects_df = pd.DataFrame(effects).sort_values('R² төмендеуі', ascending=False)
            st.subheader('Параметрді алып тастағанда R² өзгерісі')
            st.dataframe(
                effects_df.style.format({'Параметрсіз R²': '{:.4f}', 'R² төмендеуі': '{:+.4f}'}),
                hide_index=True, use_container_width=True
            )
            strongest = effects_df.iloc[0]
            if strongest['R² төмендеуі'] > 0:
                st.success(f"Ең көп әсер ететін параметр: {strongest['Параметр']} (R² төмендеуі: {strongest['R² төмендеуі']:.4f})")
            else:
                st.info('Екі параметрдің ешқайсысын алып тастағанда тест R² төмендеген жоқ.')

            # Тарихи айлар: оқыту айлары үшін толық деректерде оқытылған модельдің сәйкестендіруі,
            # тест айлары үшін тек оқыту бөлігінде үйретілген модельдің болжамы.
            all_predictions = reg.predict(monthly[reg_cols])
            all_predictions[-ntest:] = reg_pred
            results = pd.DataFrame({'Ай':monthly['ai'].dt.strftime('%Y-%m').values,
                                    'Нақты табыс':monthly['tabys'].values,
                                    'Болжам':all_predictions})
            results['Қателік'] = abs(results['Нақты табыс']-results['Болжам'])
            results['Қателік (%)'] = np.where(results['Нақты табыс']!=0,results['Қателік']/results['Нақты табыс']*100,np.nan)
            st.subheader('Нақты және болжамды табыстар')
            st.dataframe(results.style.format({'Нақты табыс':'{:,.0f} ₸','Болжам':'{:,.0f} ₸','Қателік':'{:,.0f} ₸','Қателік (%)':'{:.2f}%'}),hide_index=True,use_container_width=True)
            st.subheader('Табыс динамикасы')
            fig,ax = plt.subplots(figsize=(10,4.5))
            ax.plot(monthly['ai'],monthly['tabys'],'o-',color='#2563eb',label='Нақты табыс')
            ax.plot(monthly['ai'],reg.predict(monthly[reg_cols]),'--',color='#16a34a',label='Регрессия сызығы (барлық ай)')
            ax.plot(test_reg['ai'],reg_pred,'s--',color='#f59e0b',label='Тест болжамы')
            ax.scatter([target_month],[predicted_income],color='#ef4444',s=110,zorder=5,label='Жаңа болжам')
            ax.set(xlabel='Ай',ylabel='Табыс (₸)')
            ax.grid(alpha=.2);ax.legend();fig.autofmt_xdate();plt.tight_layout();st.pyplot(fig);plt.close(fig)

with tab2:
    st.subheader('Абонементті жаңартуды болжау')
    if df.empty:
        st.warning('Клиент деректері жоқ.')
    else:
        df = df.sort_values('id',ascending=False).drop_duplicates('client_id').reset_index(drop=True)
        numeric_cols = ['qatysu','zhenildikPaiyzy','baga','uzaqtygy','zhanartty']
        for c in numeric_cols:
            df[c] = pd.to_numeric(df[c],errors='coerce')
        df['abonement_turi'] = df['abonement_turi'].fillna('Белгісіз').astype(str)
        df = df.dropna(subset=numeric_cols)
        df = df[df['zhanartty'].isin([0,1]) & (df['uzaqtygy']>=0)].copy()
        cls_num_cols = ['qatysu','zhenildikPaiyzy','baga','uzaqtygy']
        cls_cols = cls_num_cols+['abonement_turi']
        cls_names = {'qatysu':'Сабаққа қатысу саны','zhenildikPaiyzy':'Жеңілдік','baga':'Абонемент бағасы','uzaqtygy':'Абонемент ұзақтығы','abonement_turi':'Абонемент түрі'}
        if len(df)<10 or df['zhanartty'].nunique()!=2 or df['zhanartty'].value_counts().min()<3:
            st.warning('Кемінде 10 бірегей клиент және әр класта кемінде 3 клиент қажет.')
        else:
            ntest = max(2,int(np.ceil(len(df)*.2)))
            train,test = train_test_split(df,test_size=ntest,random_state=42,stratify=df['zhanartty'])
            def preprocess():
                return ColumnTransformer([('num',StandardScaler(),cls_num_cols),('cat',OneHotEncoder(handle_unknown='ignore'),['abonement_turi'])])
            models = {'Logistic Regression':Pipeline([('prep',preprocess()),('model',LogisticRegression(max_iter=1000))]),'Random Forest':Pipeline([('prep',preprocess()),('model',RandomForestClassifier(n_estimators=150,max_depth=5,min_samples_leaf=2,random_state=42))])}
            folds = min(5,int(train['zhanartty'].value_counts().min()))
            if folds<2:
                st.warning('Оқыту бөлігінде әр кластан кемінде 2 клиент қажет.')
            else:
                cv = StratifiedKFold(n_splits=folds,shuffle=True,random_state=42)
                scores = {name:cross_val_score(model,train[cls_cols],train['zhanartty'].astype(int),cv=cv,scoring='accuracy').mean() for name,model in models.items()}
                best_name = max(scores,key=scores.get)
                cls = models[best_name]
                cls.fit(train[cls_cols],train['zhanartty'].astype(int))
                test_pred = cls.predict(test[cls_cols])
                accuracy = accuracy_score(test['zhanartty'].astype(int),test_pred)
                st.metric('Accuracy (тест)',f'{accuracy*100:.1f}%')
                st.caption(f'Таңдалған модель: {best_name}')
                st.divider()
                st.subheader('Клиент параметрлері')
                c1,c2 = st.columns(2)
                attendance = c1.number_input('Сабаққа қатысу саны',min_value=0,max_value=max(100,int(df['qatysu'].max())),value=5)
                discount = c2.number_input('Жеңілдік (%)',min_value=0.0,max_value=100.0,value=10.0,step=5.0)
                c3,c4 = st.columns(2)
                price = c3.number_input('Абонемент бағасы (₸)',min_value=0.0,value=float(df['baga'].median()),step=1000.0)
                duration = c4.number_input('Абонемент ұзақтығы (күн)',min_value=1,value=max(1,int(df['uzaqtygy'].median())))
                abonement_type = st.selectbox('Абонемент түрі',options=sorted(df['abonement_turi'].unique().tolist()))
                values = pd.DataFrame([{'qatysu':attendance,'zhenildikPaiyzy':discount,'baga':price,'uzaqtygy':duration,'abonement_turi':abonement_type}])
                prob = float(cls.predict_proba(values)[0,1])
                result = int(cls.predict(values)[0])
                if st.button('Жаңартуды болжау',type='primary'):
                    st.success('Абонементті жаңартуы ықтимал' if result==1 else 'Абонементті жаңартпауы ықтимал')
                    st.progress(prob)
                    st.write(f'Жаңарту ықтималдығы: **{prob*100:.1f}%**')
                all_pred = cls.predict(df[cls_cols])
                all_prob = cls.predict_proba(df[cls_cols])[:,1]
                actual = df['zhanartty'].astype(int)
                cm = confusion_matrix(actual,all_pred,labels=[0,1])
                tn,fp,fn,tp = cm.ravel()
                st.divider()
                st.subheader('Confusion Matrix — барлық бірегей клиенттер')
                st.caption('Матрица оқыту және тест клиенттерін бірге қамтиды; Accuracy (тест) тек тест деректерінен есептелген.')
                fig,ax = plt.subplots(figsize=(6,4.5))
                ConfusionMatrixDisplay(confusion_matrix=cm,display_labels=['Жаңартпады','Жаңартты']).plot(ax=ax,cmap='Blues',colorbar=False,values_format='d')
                ax.set_xlabel('Болжанған нәтиже');ax.set_ylabel('Нақты нәтиже');plt.tight_layout();st.pyplot(fig);plt.close(fig)
                c1,c2 = st.columns(2)
                c1.write(f'**Дұрыс жаңартпады:** {tn}  |  **Дұрыс жаңартты:** {tp}')
                c2.write(f'**Қате жаңартты деді:** {fp}  |  **Қате жаңартпады деді:** {fn}')
                results = pd.DataFrame({'Клиент':df['client_name'].values,'Абонемент түрі':df['abonement_turi'].values,'Қатысу саны':df['qatysu'].values,'Жеңілдік (%)':df['zhenildikPaiyzy'].values,'Бағасы':df['baga'].values,'Ұзақтығы (күн)':df['uzaqtygy'].values,'Нақты нәтиже':actual.map({0:'Жаңартпады',1:'Жаңартты'}).values,'Болжам':pd.Series(all_pred).map({0:'Жаңартпады',1:'Жаңартты'}).values,'Ықтималдық (%)':all_prob*100})
                results['Дұрыс па?'] = np.where(actual.values==all_pred,'Дұрыс','Қате')
                st.subheader('Барлық клиенттердің нақты және болжамды нәтижелері')
                st.dataframe(results.sort_values('Клиент').style.format({'Бағасы':'{:,.0f} ₸','Жеңілдік (%)':'{:.1f}%','Ықтималдық (%)':'{:.1f}%'}),hide_index=True,use_container_width=True)
